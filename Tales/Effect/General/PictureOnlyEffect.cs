namespace Weaver.Tales.Effect;

[StoryEffect("PICTONLY")]
public class PictureOnlyEffect : IStoryEffect
{
    public static PictureOnlyEffect Create(string[] args)
    {
        CheckNumberArguments(args,0,0);

        PictureOnlyEffect ret = new() { };

        return ret;
    }

    public override void ApplyEffect(IStoryManager story)
    {
        story.GetPictureManager().SetDisplayType(DisplayType.PICTURE_ONLY);
    }

    public override string[] GetArguments()
    {
        return [ ];
    }
}