using System;
using System.Collections.Generic;
using System.Runtime.Serialization;
using System.Text.Json.Serialization;

namespace Weaver.Tales;

/// <summary>
/// A Story narrative structure.
/// Stores and manages every paragraphs from the story.
/// The story is structured as a graph, and can be used to implement multiple-choice narratives.
/// The entry point depends on implementation, by it is generally the first paragraph from the list.
/// </summary>
public class Story
{
    public static TextWriter Out;


    public static void LogError(string message, params object[] args)
    {
        Out?.WriteLine(string.Format(message, args));
    }

    public static void LogInfo(string message, params object[] args)
    {
        Out?.WriteLine(string.Format(message, args));
    }

    private readonly List<StoryParagraph> _paragraphs = new();
    private readonly Dictionary<string, StoryParagraph> _paragraphsIndex = new();

    /// <summary>
    /// The title of the story.
    /// </summary>
    public string Name { get; set; }

    /// <summary>
    /// Description of the story.
    /// </summary>
    public string Description { get; set; }
    // TODO Creation Date, Author(s) and other credits, language, 
    // TODO Combat system, default character sheet and character creation

    /// <summary>
    /// The complete list of the paragraphs.
    /// </summary>
    public IEnumerable<StoryParagraph> Paragraphs { get { return _paragraphs; } }

    /// <summary>
    /// Add a paragraph to the story. Uses the paragraph's Id as a key.
    /// </summary>
    /// <param name="paragraph"></param>
    public void AddParagraph(StoryParagraph paragraph)
    {
        _paragraphsIndex.Add(paragraph.Id, paragraph);
        _paragraphs.Add(paragraph);
    }

    /// <summary>
    /// Checks if the given string is the key of an existing paragraph.
    /// </summary>
    /// <param name="id"></param>
    /// <returns></returns>
    public bool HasParagraph(string id)
    {
        return _paragraphsIndex.ContainsKey(id);
    }

    /// <summary>
    /// Get the paragraph identified by the given key.
    /// </summary>
    /// <param name="id"></param>
    /// <returns></returns>
    public StoryParagraph GetParagraph(string id)
    {
        return _paragraphsIndex[id];
    }

    [OnDeserialized]
    internal void OnDeserializedMethod(StreamingContext context)
    {
        foreach (StoryParagraph paragraph in _paragraphs)
        {
            _paragraphsIndex[paragraph.Id] = paragraph;
        }
        foreach (StoryParagraph paragraph in _paragraphs)
        {
            foreach(StoryChoice choice in paragraph.Choices)
            {
                choice.Next = _paragraphsIndex[choice.ParagraphId];
            }
        }
    }
}