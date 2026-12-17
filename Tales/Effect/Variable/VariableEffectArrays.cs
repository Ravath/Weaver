using System;
using System.Collections.Generic;
using System.Linq;
using Weaver.Heroes.Body;
using Weaver.Heroes.Body.Value;

namespace Weaver.Tales.Effect;


[StoryEffect("ADD[]")]
public class ArrayAddEffect : VariableEffect
{
    public ArrayAddEffect(string modulePath, string strVal) : base(modulePath, strVal)
    {
    }

    public override string EffectName => "ADD[]";

    public static ArrayAddEffect Create(string[] args)
    {
        CheckNumberArguments(args,2,2);
        
        string strPath = args[0].Trim();
        string strVal = args[1].Trim();
        ArrayAddEffect ret = new(strPath, strVal);

        return ret;
    }

    public override void ActuateInt(IStoryManager story, int val)
    {
        ValueModule<List<int>> vi = story.GetBaseModule().GetRegisteredByPath<ValueModule<List<int>>>(ModulePath);
        vi.BaseValue.Add(val);
    }

    public override void ActuateStr(IStoryManager story, string val)
    {
        ValueModule<List<string>> vi = story.GetBaseModule().GetRegisteredByPath<ValueModule<List<string>>>(ModulePath);
        vi.BaseValue.Add(val);
    }
}

[StoryEffect("SET[]")]
public class ArraySetEffect : VariableEffect
{
    public ArraySetEffect(string modulePath, string strVal) : base(modulePath, strVal)
    {
    }

    public override string EffectName => "SET[]";

    public static ArraySetEffect Create(string[] args)
    {
        CheckNumberArguments(args,2,2);
        
        string strPath = args[0].Trim();
        string strVal = args[1].Trim();
        ArraySetEffect ret = new(strPath, strVal);

        return ret;
    }

    public override void ActuateInt(IStoryManager story, int val)
    {
        var m = story.GetBaseModule().CreateValueModuleIfNotExist<List<int>>(ModulePath, new List<int>());
        m.BaseValue.Clear();
        m.BaseValue.Add(val);
    }

    public override void ActuateStr(IStoryManager story, string val)
    {
        var m = story.GetBaseModule().CreateValueModuleIfNotExist<List<string>>(ModulePath, new List<string>());
        m.BaseValue.Clear();
        m.BaseValue.Add(val);
    }
}

[StoryEffect("REM[]")]
public class ArrayRemoveEffect : VariableEffect
{
    public ArrayRemoveEffect(string modulePath, string strVal) : base(modulePath, strVal)
    {
    }

    public override string EffectName => "REM[]";

    public static ArrayRemoveEffect Create(string[] args)
    {
        CheckNumberArguments(args,2,2);
        
        string strPath = args[0].Trim();
        string strVal = args[1].Trim();
        ArrayRemoveEffect ret = new(strPath, strVal);

        return ret;
    }

    public override void ApplyEffect(IStoryManager story)
    {
        var m = story.GetBaseModule().GetRegisteredByPath<ValueModule<List<int>>>(ModulePath);
        m.Unregister(m.Parent);
    }

    public override void ActuateInt(IStoryManager story, int val)
    {
        var m = story.GetBaseModule().GetRegisteredByPath<ValueModule<List<int>>>(ModulePath);
        m.BaseValue.Remove(val);
    }

    public override void ActuateStr(IStoryManager story, string val)
    {
        var m = story.GetBaseModule().GetRegisteredByPath<ValueModule<List<string>>>(ModulePath);
        m.BaseValue.Remove(val);
    }
}