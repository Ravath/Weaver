using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using ClosedXML.Excel;
using Weaver.Tales;
using Weaver.Tales.Effect;

namespace Weaver.Tales.Import;

public class ExcelImport : AbsImport
{
    public ExcelImport(IStoryManager story) : base(story)
    {
    
    }

    public static string GetCellString(IXLRow row, int columnNumber)
    {
        return row.Cell(columnNumber).Value.ToString()?.Trim() ?? "";
    }

    public static void CreateDefaultExcel(string name)
    {
        using var workbook = new XLWorkbook();
        var worksheet = workbook.Worksheets.Add("Story");
        worksheet.Cell("A1").Value = "ID";
        worksheet.Cell("B1").Value = "Tag";
        worksheet.Cell("C1").Value = "Text";
        worksheet.Cell("D1").Value = "DevNotes";
        worksheet.Cell("E1").Value = "Choices";
        worksheet.Cell("F1").Value = "Effects";
        worksheet.Cell("G1").Value = "PostEffects";
        worksheet.FirstRow().Style
            .Font.SetBold()
            .Fill.SetBackgroundColor(XLColor.CornflowerBlue)
            .Alignment.SetHorizontal(XLAlignmentHorizontalValues.Center);
        workbook.SaveAs(name);
    }

    public Story ReadFromExcel(string fileName)
    {
        using var workbook = new XLWorkbook(fileName);
        Story ret_story = new();

        foreach(var row in workbook.Worksheet(1).Rows().Skip(1))
        {
            // Get row values
            string id = GetCellString(row, 1);
            string tag = GetCellString(row, 2);
            string text = GetCellString(row, 3);
            string devNotes = GetCellString(row, 4);
            string choices = GetCellString(row, 5);
            string effects = GetCellString(row, 6);
            string posteffects = GetCellString(row, 7);

            // Check and clean values
            // -- Id
            if(string.IsNullOrEmpty(id)) {
                Story.LogInfo("Skipped row '{0}'.", row.RowNumber());
                break;
            }
            // -- Tag
            tag = tag.Replace("\n","");
            tag = tag.Replace("\r","");
            // -- text
            // Nothing
            // -- devNotes
            // Nothing
            // -- choices
            choices = choices.Replace("\n","");
            choices = choices.Replace("\r","");
            // choices = choices.Replace("\"","");
            // choices = choices.Replace("”","");
            // -- effects
            effects = effects.Replace("\n","");
            effects = effects.Replace("\r","");
            // effects = effects.Replace(" ","");
            // -- posteffects
            posteffects = posteffects.Replace("\n","");
            posteffects = posteffects.Replace("\r","");

            // Init the paragraph
            StoryParagraph row_paragraph = new()
            {
                Id = id,
                Text = text,
                DevNotes = devNotes
            };

            // Choices
            var paragraphChoices = choices.Split(';');
            foreach(string choiceString in paragraphChoices)
            {
                if(string.IsNullOrWhiteSpace(choiceString))
                    continue;
                
                string[] choiceArgs = choiceString.Split(':');

                if(choiceArgs.Length < 1 || choiceArgs.Length > 2)
                {
                    Story.LogError("Row {0}. Link choice has wrong number of arguments : '{1}'.",
                        row.RowNumber(),
                        string.Join(":", choiceArgs));
                    break; // Dont continue to parse this choice.
                }
                else if(choiceArgs.Length != 2)
                {
                    // If no text and only one Label, than use "Continuer" as text.
                    if(paragraphChoices.Length == 1)
                    {
                        choiceArgs = [choiceArgs[0], "Continuer",];
                    } else {
                        Story.LogError("Row {0}. Incompatible Choice implementation :  '{1}'.",
                            row.RowNumber(),
                            string.Join(":", choiceArgs));
                        break; // Dont continue to parse this choice.
                    }
                }

                // Add the new choice to the paragraph
                string choiceId = choiceArgs[0].Trim();
                string choiceText = choiceArgs[1].Trim();
                row_paragraph.Choices.Add(new StoryChoice()
                {
                    ParagraphId = choiceId,
                    Text = choiceText
                });
            }

            // Tags
            var convertedTags = tag.Split(';');
            foreach(string s in convertedTags)
            {
                row_paragraph.Tags.Add(s.Trim().ToUpper());
            }

            // Effects
            var convertedEffects = GetEffects(effects.Split(';'), row);
            row_paragraph.Effects.AddRange(convertedEffects);

            // Post-Effects
            convertedEffects.Clear();
            convertedEffects = GetEffects(posteffects.Split(';'), row);
            row_paragraph.PostEffects.AddRange(convertedEffects);

            // Add to Story
            ret_story.AddParagraph(row_paragraph);
        }

        // Post process the paragraphs
        foreach(var paragraph in ret_story.Paragraphs)
        {
            PostProcessParagraph(paragraph, ret_story);
        }

        return ret_story;
    }
}