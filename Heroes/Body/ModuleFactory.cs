using System.Globalization;
using Weaver.Heroes.Body.Value;
using Weaver.Heroes.Luck;

namespace Weaver.Heroes.Body;

/// <summary>
/// Parses an indented module description and builds its module tree.
/// </summary>
/// <remarks>
/// The built-in types are <c>Module</c>, <c>Int</c>, <c>String</c>, <c>String[]</c>,
/// <c>StringList</c>, and value references <c>Ref&lt;Int&gt;</c>, <c>Ref&lt;String&gt;</c>, and
/// <c>Ref&lt;String[]&gt;</c>. <c>Roll</c> evaluates a dice formula into an integer value, while
/// <c>Snapshot&lt;Int&gt;</c> copies an existing integer value. Constructor arguments are
/// comma-separated and may be quoted.
/// </remarks>
public sealed class ModuleFactory
{
    private readonly Dictionary<string, Func<ModuleCreationContext, Module>> _types =
        new(StringComparer.OrdinalIgnoreCase);

    public ModuleFactory()
    {
        RegisterType("Module", context =>
        {
            EnsureArgumentCount(context, 0, 0);
            return new Module(context.Name);
        });
        RegisterType("Int", context =>
        {
            EnsureArgumentCount(context, 0, 1);
            return new ValueModule<int>(
                context.Name,
                context.Arguments.Count == 0
                    ? 0
                    : int.Parse(context.GetArgument(0), CultureInfo.InvariantCulture));
        });
        RegisterType("String", context =>
        {
            EnsureArgumentCount(context, 0, 1);
            return new ValueModule<string>(
                context.Name,
                context.Arguments.Count == 0 ? string.Empty : context.GetArgument(0));
        });
        RegisterType("String[]", context => new ValueModule<string[]>(
            context.Name,
            context.Arguments.ToArray()));
        RegisterType("StringList", context => new ValueModule<List<string>>(
            context.Name,
            context.Arguments.ToList()));
        RegisterType("Ref<Int>", context =>
        {
            EnsureArgumentCount(context, 1, 1);
            return new IndirectValueModule<int>(
                context.Name,
                context.ResolveValue<int>(context.GetArgument(0)));
        });
        RegisterType("Ref<String>", context =>
        {
            EnsureArgumentCount(context, 1, 1);
            return new IndirectValueModule<string>(
                context.Name,
                context.ResolveValue<string>(context.GetArgument(0)));
        });
        RegisterType("Ref<String[]>", context =>
        {
            EnsureArgumentCount(context, 1, 1);
            return new IndirectValueModule<string[]>(
                context.Name,
                context.ResolveValue<string[]>(context.GetArgument(0)));
        });
        RegisterType("Roll", context =>
        {
            EnsureArgumentCount(context, 1, 1);
            string formula = context.GetArgument(0);
            var roll = Roll.Parse(formula)
                ?? throw new FormatException($"Invalid dice formula '{formula}'.");
            roll.Roll();
            return new ValueModule<int>(context.Name, roll.NetResult);
        });
        RegisterType("Snapshot<Int>", context =>
        {
            EnsureArgumentCount(context, 1, 1);
            return new ValueModule<int>(
                context.Name,
                context.ResolveValue<int>(context.GetArgument(0)).Value);
        });
    }

    /// <summary>
    /// Registers a custom type name that can be used after the colon in a declaration.
    /// </summary>
    public void RegisterType(string typeName, Func<ModuleCreationContext, Module> create)
    {
        if (string.IsNullOrWhiteSpace(typeName))
            throw new ArgumentException("A module type name is required.", nameof(typeName));
        ArgumentNullException.ThrowIfNull(create);
        if (!_types.TryAdd(typeName, create))
            throw new ArgumentException($"A module type named '{typeName}' is already registered.", nameof(typeName));
    }

    /// <summary>
    /// Parses a file. Top-level declarations are placed under a synthetic root module.
    /// </summary>
    public Module ParseFile(string filePath, string rootName = "Root")
    {
        if (string.IsNullOrWhiteSpace(filePath))
            throw new ArgumentException("A file path is required.", nameof(filePath));
        using var reader = File.OpenText(filePath);
        return Parse(reader, new Module(rootName));
    }

    /// <summary>
    /// Parses text. Top-level declarations are placed under a synthetic root module
    /// with the given name.
    /// </summary>
    public Module ParseText(string text, string rootName = "Root")
    {
        ArgumentNullException.ThrowIfNull(text);
        using var reader = new StringReader(text);
        return Parse(reader, new Module(rootName));
    }

    /// <summary>
    /// Parses text and registers top-level declarations directly under the supplied root.
    /// </summary>
    public Module ParseText(string text, Module root)
    {
        ArgumentNullException.ThrowIfNull(text);
        ArgumentNullException.ThrowIfNull(root);
        using var reader = new StringReader(text);
        return Parse(reader, root);
    }

    private Module Parse(TextReader reader, Module rootModule)
    {
        if (string.IsNullOrWhiteSpace(rootModule.ModuleName))
            throw new ArgumentException("A root module name is required.", nameof(rootModule));
        var root = new ModuleNode(rootModule);
        var parents = new Stack<(int Indent, ModuleNode Node)>();
        parents.Push((-1, root));

        string? line;
        var lineNumber = 0;
        while ((line = reader.ReadLine()) != null)
        {
            lineNumber++;
            if (string.IsNullOrWhiteSpace(line) || line.TrimStart().StartsWith("#", StringComparison.Ordinal))
                continue;

            var indent = GetIndent(line);
            while (parents.Peek().Indent >= indent)
                parents.Pop();

            if (parents.Count == 0)
                throw new FormatException($"Invalid indentation at line {lineNumber}.");

            var declaration = ParseDeclaration(line.Trim(), lineNumber);
            var parent = parents.Peek().Node;
            if (parent.Children.Any(child =>
                    string.Equals(child.Declaration!.Name, declaration.Name, StringComparison.Ordinal)))
                throw new FormatException(
                    $"Duplicate module name '{declaration.Name}' at line {lineNumber}.");

            var node = new ModuleNode(declaration, parent);
            parent.Children.Add(node);
            parents.Push((indent, node));
        }

        BuildAllModules(root);
        return rootModule;
    }

    private void BuildAllModules(ModuleNode node)
    {
        CreateModule(node);
        foreach (var child in node.Children)
            BuildAllModules(child);
    }

    private Module CreateModule(ModuleNode node)
    {
        if (node.Module != null)
            return node.Module;
        if (node.IsCreating)
            throw new InvalidOperationException(
                $"Circular module construction detected at '{node.Declaration!.Name}'.");

        node.IsCreating = true;
        try
        {
            var declaration = node.Declaration!;
            if (!_types.TryGetValue(declaration.TypeName, out var create))
                throw new FormatException(
                    $"Unknown module type '{declaration.TypeName}' at line {declaration.LineNumber}.");

            var parent = CreateModule(node.Parent!);
            var context = new ModuleCreationContext(
                declaration.Name,
                parent,
                declaration.Arguments,
                modulePath => ResolveModule(node, modulePath));
            var module = create(context);
            if (module == null)
                throw new InvalidOperationException($"The factory for '{declaration.TypeName}' returned null.");
            if (!string.Equals(module.ModuleName, declaration.Name, StringComparison.Ordinal))
                throw new InvalidOperationException(
                    $"The factory for '{declaration.TypeName}' created module '{module.ModuleName}' instead of '{declaration.Name}'.");
            if (module.Parent != null)
                throw new InvalidOperationException(
                    $"The factory for '{declaration.TypeName}' returned an already registered module.");

            parent.Register(module);
            node.Module = module;
            return module;
        }
        finally
        {
            node.IsCreating = false;
        }
    }

    private Module ResolveModule(ModuleNode node, string modulePath)
    {
        if (string.IsNullOrWhiteSpace(modulePath))
            throw new ArgumentException("A module path is required.", nameof(modulePath));

        for (var scope = node.Parent; scope != null; scope = scope.Parent)
        {
            if (TryFindNode(scope, modulePath, out var target))
                return CreateModule(target);
        }

        throw new KeyNotFoundException(
            $"Module path '{modulePath}' could not be resolved from '{node.Parent!.Module!.FullModuleName}'.");
    }

    private static bool TryFindNode(ModuleNode scope, string modulePath, out ModuleNode target)
    {
        var parts = modulePath.Split('.');
        if (parts.Length == 0 || parts.Any(string.IsNullOrWhiteSpace))
            throw new ArgumentException($"Invalid module path '{modulePath}'.", nameof(modulePath));
        var current = scope;
        var firstPart = 0;

        if (parts.Length > 0 &&
            string.Equals(parts[0], scope.Root.Module!.ModuleName, StringComparison.Ordinal))
        {
            current = scope.Root;
            firstPart = 1;
        }

        for (var index = firstPart; index < parts.Length; index++)
        {
            var child = current.Children.FirstOrDefault(candidate =>
                string.Equals(candidate.Declaration!.Name, parts[index], StringComparison.Ordinal));
            if (child == null)
            {
                target = null!;
                return false;
            }
            current = child;
        }

        target = current;
        return true;
    }

    private static void EnsureArgumentCount(ModuleCreationContext context, int minimum, int maximum)
    {
        if (context.Arguments.Count < minimum || context.Arguments.Count > maximum)
            throw new FormatException(
                $"Module '{context.Name}' expects {minimum}" +
                (minimum == maximum ? "" : $" to {maximum}") +
                $" constructor arguments, but received {context.Arguments.Count}.");
    }

    private static int GetIndent(string line)
    {
        var indent = 0;
        foreach (var character in line)
        {
            if (character == ' ')
                indent++;
            else if (character == '\t')
                indent += 4 - indent % 4;
            else
                break;
        }

        return indent;
    }

    private static ModuleDeclaration ParseDeclaration(string line, int lineNumber)
    {
        var separator = line.IndexOf(':');
        var name = (separator < 0 ? line : line[..separator]).Trim();
        if (name.Length == 0)
            throw new FormatException($"Missing module name at line {lineNumber}.");

        if (separator < 0)
            return new ModuleDeclaration(name, "Module", Array.Empty<string>(), lineNumber);

        var typeExpression = line[(separator + 1)..].Trim();
        var openParen = typeExpression.IndexOf('(');
        if (openParen < 0)
            return new ModuleDeclaration(name, typeExpression, Array.Empty<string>(), lineNumber);
        if (!typeExpression.EndsWith(')'))
            throw new FormatException($"Unclosed constructor arguments at line {lineNumber}.");

        var typeName = typeExpression[..openParen].Trim();
        if (typeName.Length == 0)
            throw new FormatException($"Missing module type at line {lineNumber}.");

        var argumentText = typeExpression[(openParen + 1)..^1];
        return new ModuleDeclaration(name, typeName, SplitArguments(argumentText, lineNumber), lineNumber);
    }

    private static IReadOnlyList<string> SplitArguments(string argumentText, int lineNumber)
    {
        if (string.IsNullOrWhiteSpace(argumentText))
            return Array.Empty<string>();

        var arguments = new List<string>();
        var start = 0;
        var depth = 0;
        char quote = '\0';
        var escaped = false;

        for (var index = 0; index < argumentText.Length; index++)
        {
            var character = argumentText[index];
            if (escaped)
            {
                escaped = false;
                continue;
            }

            if (quote != '\0')
            {
                if (character == '\\')
                    escaped = true;
                else if (character == quote)
                    quote = '\0';
                continue;
            }

            if (character == '"' || character == '\'')
                quote = character;
            else if (character == '(' || character == '[' || character == '{')
                depth++;
            else if (character == ')' || character == ']' || character == '}')
                depth--;
            else if (character == ',' && depth == 0)
            {
                arguments.Add(ParseArgument(argumentText[start..index], lineNumber));
                start = index + 1;
            }

            if (depth < 0)
                throw new FormatException($"Unbalanced constructor arguments at line {lineNumber}.");
        }

        if (quote != '\0' || depth != 0 || escaped)
            throw new FormatException($"Unclosed constructor argument at line {lineNumber}.");

        arguments.Add(ParseArgument(argumentText[start..], lineNumber));
        return arguments;
    }

    private static string ParseArgument(string argument, int lineNumber)
    {
        argument = argument.Trim();
        if (argument.Length >= 2 &&
            (argument[0] == '"' || argument[0] == '\'') &&
            argument[^1] == argument[0])
        {
            var quote = argument[0];
            var value = argument[1..^1];
            return value.Replace($"\\{quote}", quote.ToString(), StringComparison.Ordinal)
                .Replace("\\\\", "\\", StringComparison.Ordinal);
        }

        if (argument.Length == 0)
            throw new FormatException($"Empty constructor argument at line {lineNumber}.");
        return argument;
    }

    private sealed record ModuleDeclaration(
        string Name,
        string TypeName,
        IReadOnlyList<string> Arguments,
        int LineNumber);

    private sealed class ModuleNode
    {
        public ModuleNode? Parent { get; }
        public ModuleNode Root => Parent?.Root ?? this;
        public ModuleDeclaration? Declaration { get; }
        public List<ModuleNode> Children { get; } = new();
        public Module? Module { get; set; }
        public bool IsCreating { get; set; }

        public ModuleNode(Module rootModule)
        {
            Declaration = new ModuleDeclaration(
                rootModule.ModuleName,
                "Module",
                Array.Empty<string>(),
                0);
            Module = rootModule;
        }

        public ModuleNode(ModuleDeclaration declaration, ModuleNode parent)
        {
            Declaration = declaration;
            Parent = parent;
        }
    }
}

/// <summary>
/// Information and helpers supplied to a registered module-type constructor.
/// </summary>
public sealed class ModuleCreationContext
{
    private readonly Func<string, Module> _resolveModule;

    public string Name { get; }
    public Module Parent { get; }
    public IReadOnlyList<string> Arguments { get; }

    internal ModuleCreationContext(
        string name,
        Module parent,
        IReadOnlyList<string> arguments,
        Func<string, Module> resolveModule)
    {
        Name = name;
        Parent = parent;
        Arguments = arguments;
        _resolveModule = resolveModule;
    }

    public string GetArgument(int index)
    {
        if (index < 0 || index >= Arguments.Count)
            throw new ArgumentOutOfRangeException(nameof(index), $"No constructor argument {index} was provided for '{Name}'.");
        return Arguments[index];
    }

    /// <summary>
    /// Resolves a module path from the closest ancestor scope containing that path.
    /// </summary>
    public Module ResolveModule(string modulePath)
    {
        if (string.IsNullOrWhiteSpace(modulePath))
            throw new ArgumentException("A module path is required.", nameof(modulePath));
        return _resolveModule(modulePath);
    }

    public IValue<T> ResolveValue<T>(string modulePath)
    {
        var module = ResolveModule(modulePath);
        if (module is IValue<T> value)
            return value;
        throw new InvalidCastException(
            $"Module '{module.FullModuleName}' does not provide a value of type '{typeof(T).Name}'.");
    }

}
