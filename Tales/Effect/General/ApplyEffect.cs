using System;
using Weaver.Tales;

namespace Weaver.Tales.Effect;

[StoryEffect("APPLY")]
public class ApplyParagraphEffect : IStoryEffect, IParagraphLink
{
    public string ParagraphId { get; set; }
    public StoryParagraph ParagraphRef { get; set; }

    public static ApplyParagraphEffect Create(string[] args)
    {
        CheckNumberArguments(args,1,1);
        
        string strarg = args[0].Trim();
        ApplyParagraphEffect ret = new()
        {
            ParagraphId = strarg
        };

        return ret;
    }

    public override void ApplyEffect(IStoryManager story)
    {
		// Apply Pre-Effects
		foreach (var effect in ParagraphRef.Effects)
		{
			effect.ApplyEffect(story);
		}
    }

    public override string[] GetArguments()
    {
        return [ParagraphId];
    }
}
