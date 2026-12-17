using System;
using Weaver.Tales;

namespace Weaver.Tales.Interface;


public interface IParagraphLink
{
    string ParagraphId { get; }
    StoryParagraph ParagraphRef { get; set; }
}