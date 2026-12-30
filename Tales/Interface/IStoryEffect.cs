
using System.Reflection;

namespace Weaver.Tales.Interface;

public abstract class IStoryEffect
{
    public abstract void ApplyEffect(IStoryManager story);

    public virtual void Actuate(object target)
    {
        ApplyEffect((IStoryManager)target);
    }

    public virtual string GetTrace()
    {
        string[] args = GetArguments();
        if(args.Length == 0)
            return EffectName;
        return EffectName + " : " + string.Join(", ", args);
    }

    public abstract string[] GetArguments();

    public virtual string EffectName
    {
        get
        {
            TypeInfo typeInfo = GetType().GetTypeInfo();
            return typeInfo.GetCustomAttribute<StoryEffectAttribute>()?.Name ?? GetType().Name;
        }
    }

    public static string GetEffectName<E>()
    {
        return typeof(E).GetTypeInfo().GetCustomAttribute<StoryEffectAttribute>()?.Name
            ?? typeof(E).Name;
    }

    public static void CheckNumberArguments(string[] args, int min, int max)
    {
        if(args.Length < min) throw new ArgumentException("Expected at least "+min+" arguments.");
        if(args.Length > max) throw new ArgumentException("Expected at most "+max+" arguments.");
    }

    protected static bool ParseBoolArgument(string arg)
    {
        bool ret = true;
        arg = arg.Trim().ToLower();

        ret = arg switch
        {
            "false" or "off" => false,
            "true" or "on" => true,
            _ => throw new ArgumentException($"Can't parse '{arg}' as boolean."),
        };
        return ret;
    }
}
