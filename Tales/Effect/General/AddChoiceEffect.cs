using System;
using Weaver.Tales;

namespace Weaver.Tales.Effect;


[StoryEffect("CHOICE")]
public class AddChoiceEffect : IStoryEffect, IParagraphLink
{
    public string ChoiceText { get; set; }
    public string ParagraphId { get; set; }
    public StoryParagraph ParagraphRef { get; set; }

    public static AddChoiceEffect Create(string[] args)
    {
        CheckNumberArguments(args,1,2);
        
        string strLabel = args[0].Trim();
        string strChoice = "Continuer";
        if(args.Length == 2)
            strChoice = args[1].Trim();
        AddChoiceEffect ret = new()
        {
            ParagraphId = strLabel,
            ChoiceText = strChoice
        };

        return ret;
    }

    public override void ApplyEffect(IStoryManager story)
    {
        story.AddChoice(new StoryChoice() {
            Next = ParagraphRef,
            ParagraphId = ParagraphId,
            Text = ChoiceText
        });
    }
    
    public override string[] GetArguments()
    {
        return [ParagraphId, ChoiceText];
    }

    public override string GetTrace()
    {
        return string.Format("{0} => {1}", ParagraphId, ChoiceText);
    }
}