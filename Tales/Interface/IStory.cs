using System.Reflection;
using Weaver.Heroes.Body;

namespace Weaver.Tales.Interface;


public interface IStoryManager
{
    public void SetParagraph(StoryParagraph paragraph);
    
    public void AddChoice(StoryChoice choice);

    public void AppendText(string text);

    public Weaver.Heroes.Body.Module GetBaseModule();

    public IPictureManager GetPictureManager();

    public IMusicManager GetMusicManager();
}
