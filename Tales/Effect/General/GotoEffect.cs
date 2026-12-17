using System;
using System.Reflection.Emit;
using Weaver.Tales;

namespace Weaver.Tales.Effect;


[StoryEffect("GOTO")]
public class GotoEffect : IStoryEffect, IParagraphLink
{
    public string ParagraphId { get; set; }
    public StoryParagraph ParagraphRef { get; set; }

    public static GotoEffect Create(string[] args)
    {
        CheckNumberArguments(args,1,1);
        
        string strarg = args[0].Trim();
        GotoEffect ret = new()
        {
            ParagraphId = strarg
        };

        return ret;
    }

    public override void ApplyEffect(IStoryManager story)
    {
        story.SetParagraph(ParagraphRef);
    }

    public override string[] GetArguments()
    {
        return [ParagraphId];
    }
}