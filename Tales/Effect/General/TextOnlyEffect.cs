namespace Weaver.Tales.Effect;


[StoryEffect("TEXTONLY")]
public class TextOnlyEffect : IStoryEffect
{
    public static TextOnlyEffect Create(string[] args)
    {
        CheckNumberArguments(args,0,0);

        TextOnlyEffect ret = new() { };

        return ret;
    }

    public override void ApplyEffect(IStoryManager story)
    {
        story.GetPictureManager().SetDisplayType(DisplayType.TEXT_ONLY);
    }

    public override string[] GetArguments()
    {
        return [ ];
    }
}