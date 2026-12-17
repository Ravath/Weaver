using System;
using System.Diagnostics;
using System.Linq;
using Weaver.Heroes.Body;
using Weaver.Heroes.Body.Value;
using Weaver.Heroes.Luck;
using Weaver.Tales.Interface;

namespace Weaver.Tales.Effect;

public enum VariableType {
    String,
    Int,
    Roll, // Actually an int
}

public abstract class VariableEffect : IStoryEffect
{
    public string ModulePath { get; set; }
    public string StrVal { get; set; }
    public VariableType Type { get; set; } = VariableType.String;

    public int GetIntVal {
        get {
            if(Type == VariableType.Roll)
            {
                rVal.Roll();
                if(negativeRoll)
                    return - rVal.NetResult;
                return rVal.NetResult;
            }
            return iVal;
        }
    }
    private int iVal;
    private readonly IRoll rVal;
    private bool negativeRoll = false;

    public VariableEffect(string modulePath, string strVal)
    {
        ModulePath = modulePath;
        StrVal = strVal;

        if(int.TryParse(strVal, out int val)) {
            // Its an int
            iVal = val;
            Type = VariableType.Int;
        } else if(strVal.StartsWith("-[") || strVal.StartsWith("[") && strVal.EndsWith("]") ) {
            // Its a Roll
            if(strVal.StartsWith("-[")) {
                rVal = Roll.Parse(strVal[2..^1]);
                negativeRoll = true;
            }else{
                rVal = Roll.Parse(strVal[1..^1]);
            }
            Type = VariableType.Roll;
        } else {
            // Assume its a boring string, do nothing
        }
    }

    public override void ApplyEffect(IStoryManager story)
    {
        string usedStr = StrVal;
        // Check if val is not a ModulePath
        if(story.GetBaseModule().HasRegisteredByPath(StrVal)) {
            Module valVar = story.GetBaseModule().GetRegisteredByPath<Module>(StrVal);
            if (valVar is ValueModule<int> vi) {
                Type = VariableType.Int;
                iVal = vi.Value;
            } else if (valVar is ValueModule<string> vs) {
                Type = VariableType.String;
                usedStr = vs.BaseValue;
            } else {
                throw new ArgumentException("Module "+StrVal+" Must be a Int or Str ValueModule.");
            }
        }

        // Assign value
        switch(Type) {
            case VariableType.String:
                ActuateStr(story, usedStr);
                break;
            case VariableType.Roll:
                rVal.Roll();
                iVal = rVal.NetResult;
                if(negativeRoll)
                    iVal *= -1;
                goto case VariableType.Int;
            case VariableType.Int:
                try { ActuateInt(story, iVal); }
                catch(ArgumentException) {
                    if(Type == VariableType.Int) {
                        Type = VariableType.String;
                        ApplyEffect(story);
                    } else { throw; }
                }

                break;
        }
    }

    public abstract void ActuateInt(IStoryManager story, int val);
    public abstract void ActuateStr(IStoryManager story, string val);

    public override string[] GetArguments()
    {
        string v = StrVal;
        if(Type == VariableType.Int)
            v = iVal.ToString();
        else if(Type == VariableType.Roll)
            v = rVal.ToMacro() + "(" + rVal.NetResult + ")";
        return [ModulePath, v];
    }
}