using System;
using System.Collections.Generic;
using Weaver.Tales.Interface;

namespace Weaver.Tales;

/// <summary>
/// The node of a story tree.
/// A collection of choices can be made from this point and lead to the next paragraph.
/// Comes with a list of effects to apply for narrative purposes.
/// </summary>
public class StoryParagraph
{
    /// <summary>
    /// Identifier of the Paragraph.
    /// </summary>
    public string Id { get; set; }

    /// <summary>
    /// Customer usage tags.
    /// </summary>
    public List<string> Tags { get; } = [];

    /// <summary>
    /// Custom string values imported from the workbook's JSON Data column.
    /// </summary>
    public Dictionary<string, string> Data { get; } = new();

    /// <summary>
    /// This paragraphs text.
    /// </summary>
    public string Text { get; set; }

    /// <summary>
    /// Development comments.
    /// </summary>
    public string DevNotes { get; set; }

    /// <summary>
    /// The list of choices that can be made from this paragraph.
    /// </summary>

    public List<IStoryChoice> Choices { get; } = [];
    /// <summary>
    /// The list of effects to apply when this paragraph is enacted.
    /// </summary>
    public List<IStoryEffect> Effects { get; } = [];

    /// <summary>
    /// The list of effects to apply when a choice has been made and a next paragraph will be enacted.
    /// </summary>
    public List<IStoryEffect> PostEffects { get; } = [];
}