using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ClosedXML.Excel;
using Newtonsoft.Json;
using Weaver.Tales;
using Weaver.Tales.Effect;

namespace Weaver.Tales.Import;

public class ExcelImport : AbsImport
{
    public const string GenerationFieldSeparator = "__SM4_GENERATION_FIELD__";

    private static readonly string[] RequiredColumns =
    {
        "ID", "Tags", "Data", "Text", "DevNotes", "Choices", "Effects", "PostEffects"
    };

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
        worksheet.Cell("B1").Value = "Tags";
        worksheet.Cell("C1").Value = "Data";
        worksheet.Cell("D1").Value = "Text";
        worksheet.Cell("E1").Value = "DevNotes";
        worksheet.Cell("F1").Value = "Choices";
        worksheet.Cell("G1").Value = "Effects";
        worksheet.Cell("H1").Value = "PostEffects";
        worksheet.FirstRow().Style
            .Font.SetBold()
            .Fill.SetBackgroundColor(XLColor.CornflowerBlue)
            .Alignment.SetHorizontal(XLAlignmentHorizontalValues.Center);
        workbook.SaveAs(name);
    }

    public Story ReadFromExcel(string fileName)
    {
        using var workbook = new XLWorkbook(fileName);
        IXLWorksheet worksheet = workbook.Worksheet(1);

        // Find column names from the header
        var columns = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
        foreach (IXLCell cell in worksheet.Row(1).CellsUsed())
        {
            string name = cell.GetString().Trim();
            if (!string.IsNullOrEmpty(name))
                columns.Add(name, cell.Address.ColumnNumber);
        }

        foreach (string column in RequiredColumns)
        {
            if (!columns.ContainsKey(column))
                throw new InvalidDataException($"The story workbook is missing the '{column}' column.");
        }

        // Validate IDs before parsing choices, which use those IDs to distinguish link-first and text-first cells.
        HashSet<string> paragraphIds = ReadParagraphIds(worksheet, columns["ID"]);

        // Each populated workbook row becomes one paragraph in the imported story.
        Story ret_story = new();

        foreach(var row in worksheet.RowsUsed().Skip(1))
        {
            // Get row values
            string id = GetCellString(row, columns["ID"]);
            string tags = GetCellString(row, columns["Tags"]);
            string data = GetCellString(row, columns["Data"]);
            string text = GetCellString(row, columns["Text"]);
            string devNotes = GetCellString(row, columns["DevNotes"]);
            string choices = GetCellString(row, columns["Choices"]);
            string effects = GetCellString(row, columns["Effects"]);
            string posteffects = GetCellString(row, columns["PostEffects"]);

            // Check and clean values
            // -- Id
            if(string.IsNullOrEmpty(id)) {
                Story.LogInfo("Skipped row '{0}'.", row.RowNumber());
                break;
            }
            // -- Tag
            // Nothing
            // -- text
            // Nothing
            // -- devNotes
            // Nothing
            // -- choices
            // Choices and effects can be separated by either semicolons or newlines in the source workbook.
            effects = NormalizeEffects(effects);
            posteffects = NormalizeEffects(posteffects);

            // Init the paragraph
            StoryParagraph row_paragraph = new()
            {
                Id = id,
                Text = text,
                DevNotes = devNotes
            };

            // Data is a JSON object; keep its values as strings for consumers such as campaign metadata.
            ReadData(data, row.RowNumber(), row_paragraph);

            // Choices
            var paragraphChoices = choices.Split(new[] { ';', '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries);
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
                else if (!paragraphIds.Contains(choiceArgs[0].Trim())
                    && paragraphIds.Contains(choiceArgs[1].Trim()))
                {
                    // Campaign workbooks put choice text before the target ID; normalize to the importer format.
                    Array.Reverse(choiceArgs);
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
            var convertedTags = tags.Split(new[] { ';', '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries);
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

    private static HashSet<string> ReadParagraphIds(IXLWorksheet worksheet, int idColumn)
    {
        var paragraphIds = new HashSet<string>(StringComparer.Ordinal);
        foreach (IXLRow row in worksheet.RowsUsed().Skip(1))
        {
            string id = GetCellString(row, idColumn);
            if (string.IsNullOrEmpty(id))
                break;

            if (!paragraphIds.Add(id))
                throw new InvalidDataException($"Paragraph ID '{id}' is used more than once in the story workbook.");
        }

        return paragraphIds;
    }

    private static string NormalizeEffects(string effects)
    {
        return string.Join(";", effects
            .Split(new[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries)
            .Select(effect =>
            {
                int separator = effect.IndexOf(':');
                if (separator < 0)
                    return effect.Trim();

                string command = effect.Substring(0, separator).Trim();
                if (command.Equals("Generation", StringComparison.OrdinalIgnoreCase)
                    || command.Equals("GenerationMod", StringComparison.OrdinalIgnoreCase))
                    return $"{command}:{effect.Substring(separator + 1).Replace(";", GenerationFieldSeparator)}";
                return effect.Trim();
            }));
    }

    private static void ReadData(string json, int rowNumber, StoryParagraph paragraph)
    {
        Dictionary<string, string> values;
        try
        {
            values = JsonConvert.DeserializeObject<Dictionary<string, string>>(json)
                ?? throw new InvalidDataException($"Row {rowNumber} has no JSON object in the Data column.");
        }
        catch (JsonException exception)
        {
            throw new InvalidDataException($"Row {rowNumber} has invalid JSON in the Data column.", exception);
        }

        // Store the parsed key/value pairs directly on the paragraph so callers need not parse JSON again.
        foreach (KeyValuePair<string, string> value in values)
            paragraph.Data.Add(value.Key, value.Value);
    }

    public static string[] GetGenerationEffectValues(string[] arguments)
    {
        if (arguments.Length == 0)
            throw new FormatException("Generation effects require a semicolon-delimited argument.");

        string[] values = string.Join(":", arguments).Replace(GenerationFieldSeparator, ";").Split(';');
        if (values.Length != 3)
            throw new FormatException("Generation effects require prompt, negative prompt, and model values.");

        return values;
    }
}