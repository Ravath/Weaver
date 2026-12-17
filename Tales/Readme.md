# Narration management package

## Import
Support the following formats:
- Excel


## Paragaph Attributes
 - *ID* : L'identifiant unique de ce paragraphe dans l'histoire.
 - *Tag* : Mots-clef a l'usage de l'utilisateur.
 - *Text* : Le paragraphe de ce moment de l'histoire affiché au joueur.
 - *DevNotes* : Des notes aue peuvent utiiser les développeurs pour ne pas se perdre.
 - *Choices* : Les choix que peut faire le joueur a cet embranchement de l'histoire.
 Si aucun, alors c'est la fin de l'histoire.
 Si un unique choix sans texte, alors le texte "Continuer" est utilisé.
 format : Label:Text(;Label:Text)*
 - *Effects* : Les effets spéciaux qui sont effectués avant l'affichage du texte.

## Effects
The differents effets sont appliqués avant l'affichage du texte, et dans l'ordre d'implementation.
Les PostEffects sont des effets appliqués après que le joueur ait fait son choix et avant de passer au paragraphe suivant.

Les effets passent par une interface IStoryManager qui doit être implémentée par l'utilisateur pour pouvoir être utilisés.

### Nomenclature
 - **\<name>** : une reference vers une image. L'utilisation dépend de l'implémentation.<br>
 Par exemple, un chemin relatif au dossier contenant le fichier de sauvegarde.
 - **\<varpath>** : un chemin de variable dans l'arbre du Module de l'histoire. Cf Wearer.Heroes.Body.
 - **\<val>** : une valeur entiere ou du texte.
 - **\<color>** : une reference vers une couleur. L'utilisation dépend de l'implémentation.<br>
 Par exemple, code couleur HTML (HEX RRGGBB: #ff5733) ou nom de couleur tel que demandé par [Godot](https://docs.godotengine.org/en/stable/classes/class_color.html#class-color-method-from-string).

### General Commands

x- WAIT(:delay): Suspend effect execution for a given amount of time. Useful for cinematics and fade-in/outs.
 - APPEND:\<text> : Appends the given text at the end of displayed paragraph.
 - CHOICE:Label:Text : Appends the given choice to the default onces.
 - GOTO:Label : continues to the paragraph with the given Label.
 - APPLY:Label : applies the pre-effects of the paragraph with the given Label.
 - TEXT_PICT : uses a picture and a text space in the GUI.
 - TEXTONLY : removes the picture space from the GUI for text only design. Setting a picture automatically should deactivate this parameter.
 - PICTONLY : removes the text space from the GUI, generally for a cinematic effect. Setting some text automatically should deactivate this parameter.

## Picture Commands

 - PICT:\<name>(:TRANSITION(:transitionTime(:delay))) : Displays the picture at \<name> with the given transition delay in ms. If no \<name> value is given, remove the current picture.
x- COLOR:\<color>(:TRANSITION(:transitionTime(:delay)) : Instead of a picture, creates a uniform \<color> screen.
x- PICT_LEFT:\<name>(:TRANSITION(:transitionTime(:delay)) : same as PICT, but centers on the left third of the screen.
x- PICT_CENTER:\<name>(:TRANSITION(:transitionTime(:delay)) : same as PICT, but centers on the center third of the screen.
x- PICT_RIGHT:\<name>(:TRANSITION(:transitionTime(:delay)) : same as PICT, but centers on the right third of the screen.

**TRANSITIONs** are:
 - FADE
 - FROM_RIGHT
 - FROM_LEFT
 - FROM_TOP
 - FROM_BOTTOM
 - STRECH_HORIZONTAL
 - STRECH_VERTICAL

### Tip
\<name> can be a filepath, but it can also be a tag refering to an index, where additional information can be provided, instead of relying on the default transition parameters.

## Music Commands

 - MUSIC:(\<name>(:loop(:transitionTime(:delay)))) : Plays the music at \<name> with the given transition time, after waiting for delay time in ms. If no \<name> value is given, stops the current music.
x - ADD_MUSIC:(\<name>(:loop(:transitionTime(:delay)))) : Plays the music on top of already played ones.
x - STOP_MUSIC:\<name>(:transitionTime(:delay)) : Plays the music on top of already played ones.

### Tip
\<name> can be a filepath, but it can also be a tag refering to an index, where additional information can be provided, instead of relying on the default transition parameters.
<br>
Additional information that can be handled that way :
 - Number of loop
 - Pitch variations
 - Insert delays between loops ...

## Variables Commands
Values can be random. use roll macros with the  '[' ']'.
Negative rolls with '-[' ']'.
See Weaver.Heroes.Luck module documentation for more details.

 - SUM:\<varpath>:\<val> : Sum the given value to the variable at \<varpath>. Sum if Integer, concatenation if string.
 - SET:\<varpath>:\<val> : Set the given value to the variable at \<varpath>. Creates if doesn't exist.
 - REM:\<varpath>		 : Remove the given variable at \<varpath>.
 - ADD[]:\<varpath>:\<val> : The given value is appended at the end of the given List array.
 - SET[]:\<varpath>:\<val> : Initializes the List array at \<varpath> with the given value.
 - REM[]:\<varpath>:\<val> : Removes the given value from the List array at \<varpath>.

## Condition Commands
Values can be random. use roll macros with the  '[' ']', and support operations +-*/.
See Weaver documentation on Luck module for more details.
Values can be \<varpath> : the value of the variable at the given path will be tested.

 - IF:\<condition>;\<effect>;\<else_effect> : only one effect (use GOTO and APPLY for more complex stuff). See Weaver.Heroes.Destiny's Readme for more details on how the parser works.
   - \<condition> : \<val>==\<val> : the variable is equal to the given value.
   - \<condition> : \<val>!=\<val> : the variable is different from the given value.
   - \<condition> : \<val>\<\<val> : the variable is inferior to the given value.
   - \<condition> : \<val>\>\<val> : the variable is superior to the given value.
   - \<condition> : \<val>\<=\<val> : the variable is inferior or equal to the given value.
   - \<condition> : \<val>\>=\<val> : the variable is superior or equal to the given value.
 - CONTAINS:\<varpath>:\<val>;\<effect>;\<else_effect> : A condition testing if the given array variable contains the given value.

### Structure of normal IF
A __IF__ command will execute the first following command if true, the second if false. 
They will not be executed by any other mean.

>IF:*condition*;<br>
&emsp;IfTrueEffect;<br>
&emsp;IfFalseEffect;

If the parser fails to find two commands following a condition, an error will arise. To prevent that, use empty commands, by letting a blank space between two __';'__.

Exemple with no *IfTrueEffect*.
>IF:*condition*;<br>
&emsp;;<br>
&emsp;IfFalseEffect;

Exemple with no *IfFalseEffect*.
>IF:*condition*;<br>
&emsp;IfTrueEffect;<br>
&emsp;;
	
### Structure of imbricated IF

The IF structure can be stacked this way in order to use multiple conditions.

>IF1:*condition*;<br>
&emsp;IF2:*condition*; // If1TrueEffect<br>
&emsp;&emsp;If2TrueEffect;<br>
&emsp;&emsp;If2FalseEffect;<br>
&emsp;If1FalseEffect;<br>
