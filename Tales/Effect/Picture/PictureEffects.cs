namespace Weaver.Tales.Effect;

[StoryEffect("PICT")]
public class PictureEffect : IStoryEffect
{
    public string Name { get; set; } = "";
    public PictureTransitionMode Mode { get; set; } = PictureTransitionMode.FADE;
    public int Fadeout { get; set; }
    public int Delay { get; set; }

    public static PictureEffect Create(string[] args)
    {
        CheckNumberArguments(args, 0, 4);

        return new PictureEffect
        {
            Name = args.Length > 0 ? args[0].Trim() : "",
            Mode = args.Length > 1
                ? Enum.Parse<PictureTransitionMode>(args[1].Trim(), true)
                : PictureTransitionMode.FADE,
            Fadeout = args.Length > 2 ? int.Parse(args[2].Trim()) : 0,
            Delay = args.Length > 3 ? int.Parse(args[3].Trim()) : 0
        };
    }

    public override void ApplyEffect(IStoryManager story)
    {
        var manager = story.GetPictureManager();
        manager.Clear();
        if(!string.IsNullOrEmpty(Name))
        {
            manager.AddPicture(Name, new PictureTransition
            {
                Transition = Mode,
                Duration = Fadeout,
                Delay = Delay
            });
        }
    }

    public override string[] GetArguments()
    {
        return [Name, Mode.ToString(), Fadeout.ToString(), Delay.ToString()];
    }
}
