namespace Weaver.Tales.Effect;

[StoryEffect("TEXT_PICT")]
public class TextAndPictureEffect : IStoryEffect
{
    public static TextAndPictureEffect Create(string[] args)
    {
        CheckNumberArguments(args,0,0);

        TextAndPictureEffect ret = new() { };

        return ret;
    }

    public override void ApplyEffect(IStoryManager story)
    {
        story.GetPictureManager().SetDisplayType(DisplayType.TEXT_AND_PICTURE);
    }

    public override string[] GetArguments()
    {
        return [ ];
    }
}