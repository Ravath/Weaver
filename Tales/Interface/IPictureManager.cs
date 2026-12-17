
namespace Weaver.Tales.Interface;

public enum PictureTransitionMode
{
    FADE,
    FROM_RIGHT,
    FROM_LEFT,
    FROM_TOP,
    FROM_BOTTOM,
    STRECH_HORIZONTAL,
    STRECH_VERTICAL,
}

public enum DisplayType
{
    TEXT_AND_PICTURE,
    PICTURE_ONLY,
    TEXT_ONLY
}

public class PictureTransition
{
    public PictureTransitionMode Transition { get; set; } = PictureTransitionMode.FADE;
    public int Duration { get; set; } = 0;
    public int Delay { get; set; } = 0;
}

public interface IPictureManager
{
    public void AddPicture(string name, PictureTransition? parameters = null);

    public void AddRight(string name, PictureTransition? parameters = null);

    public void AddLeft(string name, PictureTransition? parameters = null);

    public void AddCenter(string name, PictureTransition? parameters = null);

    public void SetColor(string colorCode, PictureTransition? parameters = null);

    public void RemovePicture(string name, PictureTransition? parameters = null);

    /// <summary>
    /// Remove every pictures.
    /// </summary>
    public void Clear();

    /// <summary>
    /// Hide or display the text panel and the picture panel.
    /// </summary>
    /// <param name="hide">True hides the text.</param>
    public void SetDisplayType(DisplayType type);
}