namespace Weaver.Tales.Effect;

[StoryEffect("MUSIC")]
public class MusicEffect : IStoryEffect
{
    public string Name { get; set; } = "";
    public bool Loop { get; set; } = true;
    public int Fadeout { get; set; }
    public int Delay { get; set; }

    public static MusicEffect Create(string[] args)
    {
        CheckNumberArguments(args, 0, 4);

        return new MusicEffect
        {
            Name = args.Length > 0 ? args[0].Trim() : "",
            Loop = args.Length > 1 ? IStoryEffect.ParseBoolArgument(args[1]) : true,
            Fadeout = args.Length > 2 ? int.Parse(args[2].Trim()) : 0,
            Delay = args.Length > 3 ? int.Parse(args[3].Trim()) : 0
        };
    }

    public override void ApplyEffect(IStoryManager story)
    {
        var manager = story.GetMusicManager();
        manager.Clear();
        if(!string.IsNullOrEmpty(Name))
        {
            manager.AddMusic(Name, Loop, new MusicTransition
            {
                Duration = Fadeout,
                Delay = Delay
            });
        }
    }

    public override string[] GetArguments()
    {
        return [Name, Loop.ToString(), Fadeout.ToString(), Delay.ToString()];
    }
}
