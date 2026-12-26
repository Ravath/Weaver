using Weaver.Tales;
using Weaver.Tales.Effect;
using Weaver.Tales.Interface;
using ClosedXML.Excel;

namespace Weaver.Tales.Import;

public abstract class AbsImport
{
    /// <summary>
    /// Used as a roundabout to access the story and ts module for some initializations.
    /// </summary>
    internal static IStoryManager targetStory;

    /// <summary>
    /// Function type instantiating a Story Effect.
    /// </summary>
    /// <param name="args">Arguments of the Effect.</param>
    /// <returns></returns>
    public delegate IStoryEffect? EffectFactory(string[] args);

    /// <summary>
    /// Teh collection of effect factories, indexed by command word.
    /// </summary>
    private Dictionary<string, EffectFactory> _effectsFactory = [];

    public AbsImport(IStoryManager target)
    {
        targetStory = target;
        // General Commands
        AddEffectFactory<AppendTextEffect>(AppendTextEffect.Create);
        AddEffectFactory<AddChoiceEffect>(AddChoiceEffect.Create);
        AddEffectFactory<GotoEffect>(GotoEffect.Create);
        AddEffectFactory<ApplyParagraphEffect>(ApplyParagraphEffect.Create);
        AddEffectFactory<TextOnlyEffect>(TextOnlyEffect.Create);
        AddEffectFactory<PictureOnlyEffect>(PictureOnlyEffect.Create);
        AddEffectFactory<TextAndPictureEffect>(TextAndPictureEffect.Create);
        // Picture commands
        AddEffectFactory<PictureEffect>(PictureEffect.Create);
        // Music commands
        AddEffectFactory<MusicEffect>(MusicEffect.Create);
        // Variable commands
        AddEffectFactory("ADD", SumVarEffect.Create);
        AddEffectFactory<SumVarEffect>(SumVarEffect.Create);
        AddEffectFactory<SetVarEffect>(SetVarEffect.Create);
        AddEffectFactory<RemoveVarEffect>(RemoveVarEffect.Create);
        AddEffectFactory<ArrayAddEffect>(ArrayAddEffect.Create);
        AddEffectFactory<ArraySetEffect>(ArraySetEffect.Create);
        AddEffectFactory<ArrayRemoveEffect>(ArrayRemoveEffect.Create);
        // Condition commands
        AddEffectFactory<ConditionEffect>(ConditionEffect.Create);
        AddEffectFactory<ContainsEffect>(ContainsEffect.Create);
    }

    /// <summary>
    /// Link the labels to paragraphs and if conditions to commands.
    /// </summary>
    /// <param name="paragraph"></param>
    /// <param name="ret_story"></param>
    public static void PostProcessParagraph(StoryParagraph paragraph, Story ret_story)
    {
        // Link choices label to paragraphs
        foreach(var choice in paragraph.Choices.OfType<StoryChoice>())
        {
            if(ret_story.HasParagraph(choice.ParagraphId))
                choice.Next = ret_story.GetParagraph(choice.ParagraphId);
            else
                Story.LogError("Paragraph {0}. Can't find paragraph Label : '{1}' in choices.",
                    paragraph.Id,
                    choice.ParagraphId);
        }

        // Get the effects that can be linked
        var links = paragraph.PostEffects
            .Concat(paragraph.Effects)
            .OfType<IParagraphLink>();
        List<IParagraphLink> cdtLinks = new();
        
        // Get the effects that can be linked, but are hidden in the condition structure
        foreach (var cdt in paragraph.PostEffects
            .Concat(paragraph.Effects)
            .OfType<ICommandArborescence>())
        {
            cdt.GetSubEffects(cdtLinks);
        }
        
        // Link Labels to paragraphs
        foreach (var effect in links.Concat(cdtLinks))
        {
            if(ret_story.HasParagraph(effect.ParagraphId))
                effect.ParagraphRef = ret_story.GetParagraph(effect.ParagraphId);
            else
                Story.LogError("Paragraph {0}. Can't find paragraph Label : '{1}' in GOTO effect.",
                    paragraph.Id,
                    effect.ParagraphId);
        }
    }

    public List<IStoryEffect> GetEffects(string[] effects, IXLRow row)
    {
        List<IStoryEffect> ret = [];

        // Convert strings to implemented effects
        foreach(string effectString in effects)
        {                
            string[] args = effectString.Split(':');
            string effectName = args[0].Trim().ToUpper();
            try {
                IStoryEffect? row_effect = GetEffectByCommand(effectName, args[1..]);
                ret.Add(row_effect); // Store even if is null

                // Error only if some text.
                // Empty string must be dealt with, for the ICommandArborescence to work properly.
                if(row_effect == null && !string.IsNullOrWhiteSpace(effectName))
                    Story.LogError("Row {0}. Could not parse effect '{1}'.",
                        row.RowNumber(),
                        effectName);
            } catch (Exception e) {
                Story.LogError("Row {0}. Exception when parsing effect '{1}' : '{2}'",
                        row.RowNumber(),
                        effectName,
                        e.Message);
            }
        }

        // Link the arborescence effects to following commands
        for(int i = ret.Count-1; i >= 0; i--)
        {
            if(ret[i] is ICommandArborescence ce)
            {
                // Check if the last command to link exists.
                if(i+ce.SubNumber >= ret.Count)
                    Story.LogError("Row {0}. Could not link Arborescence Command {1} to following Effect. No command at position {2}.",
                        row.RowNumber(),
                        ce.GetType().Name,
                        i+ce.SubNumber);
                // Assume if we can link to the last command, we can link the other ones to.
                else {
                    // Give the commands to the arborescence
                    ce.AddSubEffects(ret.GetRange(i+1, ce.SubNumber).ToArray());
                    // Remove the given commands
                    for(int j = 0; j < ce.SubNumber; j++)
                        ret.RemoveAt(i+1);
                }
            }
        }

        // THEN, remove the null effects due to empty strings
        ret.RemoveAll(x => x == null);

        return ret;
    }



    public void AddEffectFactory(string commandName, EffectFactory factory)
    {
        _effectsFactory.Add(commandName, factory);
    }

    public void AddEffectFactory<EF>(EffectFactory factory) where EF : IStoryEffect
    {
        AddEffectFactory(IStoryEffect.GetEffectName<EF>(), factory);
    }

    public IStoryEffect? GetEffectByCommand(string commandName, string[] arguments)
    {
        IStoryEffect? ret_effect = null;

        if(_effectsFactory.ContainsKey(commandName))
            ret_effect = _effectsFactory[commandName](arguments);
        else
        {
            if(commandName != "")
                Story.LogError("Could not find command '{0}' in factory.", commandName);
        }

        return ret_effect;
    }
}