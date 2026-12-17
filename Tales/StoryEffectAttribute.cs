namespace Weaver.Tales;

[AttributeUsage(AttributeTargets.Class)]
public class StoryEffectAttribute : Attribute
{
    public string Name{get;set;}

    public StoryEffectAttribute(string name)
    {
        Name = name;
    }
}
