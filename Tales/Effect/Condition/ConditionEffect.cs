using System;
using System.Collections.Generic;
using System.Diagnostics;
using Weaver.Tales.Import;
using Weaver.Tales.Interface;
using Weaver.Heroes.Destiny;
using Weaver.Heroes.Luck;

namespace Weaver.Tales.Effect;

public interface ICommandArborescence
{
    public int SubNumber { get; }
    public void AddSubEffects(IStoryEffect[] subs);
    public void GetSubEffects<T>(IList<T> subeffects);
}

[StoryEffect("IF")]
public class ConditionEffect : IStoryEffect, ICommandArborescence
{
    public IStoryEffect ifTrue;
    public IStoryEffect ifFalse;

    /// <summary>
    /// The macro to execute for checking the condition.
    /// </summary>
    public ICondition Condition { get; set; }

    protected bool _isTrue;

    public static ConditionEffect Create(string[] args)
    {
        CheckNumberArguments(args,1,1);
        
        string strarg = args[0].Trim().Replace(" ", "");

        ICondition? condition = Weaver.Heroes.Destiny.Condition.Parse(strarg, AbsImport.targetStory.GetBaseModule());
        if(condition == null)
            Story.LogError("Cant parse the condition formula : '{0}'.", strarg);

        ConditionEffect ret = new()
        {
            Condition = condition!
        };

        return ret;
    }

    public override void ApplyEffect(IStoryManager story)
    {
        // Test the condition
        _isTrue = Condition?.IsTrue ?? false;
        if(_isTrue) {
            ifTrue?.ApplyEffect(story);
        } else {
            ifFalse?.ApplyEffect(story);
        }
    }

    public int SubNumber { get => 2; }

    public void AddSubEffects(IStoryEffect[] subs)
    {
        Debug.Assert(subs.Length == SubNumber);
        ifTrue = subs[0];
        ifFalse = subs[1];
    }

    public void GetSubEffects<T>(IList<T> subeffects)
    {
        if(ifFalse is T g1)
            subeffects.Add(g1);
        if(ifFalse is ICommandArborescence c1)
            c1.GetSubEffects<T>(subeffects);
        if(ifTrue is T g2)
            subeffects.Add(g2);
        if(ifTrue is ICommandArborescence c2)
            c2.GetSubEffects<T>(subeffects);
    }

    public override string[] GetArguments()
    {
        return [Condition.ToMacro(), _isTrue?"SUCCESS" : "FAILURE"];
    }
}