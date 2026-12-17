
namespace Weaver.Tales.Interface;


public class MusicTransition
{
    public int Duration { get; set; } = 0;
    public int Delay { get; set; } = 0;
}

public interface IMusicManager
{
    public void AddMusic(string name, bool loop = true, MusicTransition? parameters = null);

    public void RemoveMusic(string name, MusicTransition? parameters = null);

    public void Clear();
    
}