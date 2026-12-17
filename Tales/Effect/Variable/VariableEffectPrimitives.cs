using System;
using Weaver.Heroes.Body;
using Weaver.Heroes.Body.Value;

namespace Weaver.Tales.Effect;


[StoryEffect("SUM")]
public class SumVarEffect : VariableEffect
{
    public SumVarEffect(string modulePath, string strVal) : base(modulePath, strVal)
    {
    }

    public static SumVarEffect Create(string[] args)
    {
        CheckNumberArguments(args,2,2);
        
        string strPath = args[0].Trim();
        string strVal = args[1].Trim();
        SumVarEffect ret = new(strPath, strVal);

        return ret;
    }

    public override void ActuateInt(IStoryManager story, int val)
    {
        var m = story.GetBaseModule().CreateValueModuleIfNotExist<int>(ModulePath, val);
        m.BaseValue += val;
    }

    public override void ActuateStr(IStoryManager story, string val)
    {
        var m = story.GetBaseModule().CreateValueModuleIfNotExist<string>(ModulePath, val);
        m.BaseValue += val;
    }
}

[StoryEffect("SET")]
public class SetVarEffect : VariableEffect
{
    public SetVarEffect(string modulePath, string strVal) : base(modulePath, strVal)
    {
    }

    public static SetVarEffect Create(string[] args)
    {
        CheckNumberArguments(args,2,2);
        
        string strPath = args[0].Trim();
        string strVal = args[1].Trim();
        SetVarEffect ret = new(strPath, strVal);

        return ret;
    }

    public override void ActuateInt(IStoryManager story, int val)
    {
        var m = story.GetBaseModule().CreateValueModuleIfNotExist<int>(ModulePath, val);
        m.BaseValue = val;
    }

    public override void ActuateStr(IStoryManager story, string val)
    {
        var m = story.GetBaseModule().CreateValueModuleIfNotExist<string>(ModulePath, val);
        m.BaseValue = val;
    }
}

[StoryEffect("REM")]
public class RemoveVarEffect : IStoryEffect
{
    public string ModulePath { get; set; }

    public static RemoveVarEffect Create(string[] args)
    {
        CheckNumberArguments(args,1,1);
        
        string strPath = args[0].Trim();

        RemoveVarEffect ret = new()
        {
            ModulePath = strPath
        };

        return ret;
    }

    public override void ApplyEffect(IStoryManager story)
    {
        Module m = story.GetBaseModule().GetRegisteredByPath<Module>(ModulePath);
        m.Unregister(m.Parent);
    }

    public override string[] GetArguments()
    {
        return [ModulePath];
    }

    public override string GetTrace()
    {
        return string.Format("{0} : {1}", "REM", ModulePath);
    }
}