using System;

namespace Weaver.Tales.Effect;

[StoryEffect("APPEND")]
public class AppendTextEffect : IStoryEffect
{
    public string Text { get; set; }

    public static AppendTextEffect Create(string[] args)
    {
        CheckNumberArguments(args,1,1);
        
        string strLabel = args[0].Trim().Replace("\\n", "\n");
        AppendTextEffect ret = new()
        {
            Text = strLabel
        };

        return ret;
    }

    public override void ApplyEffect(IStoryManager story)
    {
        story.AppendText(Text);
    }

    public override string[] GetArguments()
    {
        return [Text];
    }
}