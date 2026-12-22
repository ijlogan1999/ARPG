using System.Collections.Generic;
using DrownedStar.Core.Data;
using Newtonsoft.Json;

namespace DrownedStar.Core.Save
{
    /// <summary>
    /// Player settings, stored apart from save slots (<c>settings.json</c>). Shape changes bump
    /// <see cref="CurrentVersion"/>; unknown/missing fields fall back to defaults.
    /// </summary>
    public sealed class SettingsSave
    {
        /// <summary>Version written by this build.</summary>
        public const int CurrentVersion = 1;

        /// <summary>Format version.</summary>
        [JsonProperty("version")] public int Version { get; set; } = CurrentVersion;

        /// <summary>Graphics.</summary>
        [JsonProperty("graphics")] public GraphicsSettings Graphics { get; set; } = new GraphicsSettings();

        /// <summary>Audio volumes 0..1.</summary>
        [JsonProperty("audio")] public AudioSettings Audio { get; set; } = new AudioSettings();

        /// <summary>Accessibility (constants.json sanity.accessibility).</summary>
        [JsonProperty("accessibility")] public AccessibilitySettings Accessibility { get; set; } = new AccessibilitySettings();

        /// <summary>Key binding overrides by action id; actions not listed use keybinds.json defaults.</summary>
        [JsonProperty("keybinds")] public Dictionary<string, KeybindSetting> Keybinds { get; set; } = new Dictionary<string, KeybindSetting>();

        /// <summary>Defaults, with accessibility defaults read from constants.json.</summary>
        public static SettingsSave CreateDefault(GameDatabase db)
        {
            var s = new SettingsSave();
            var a = db.Constants.Sanity.Accessibility;
            s.Accessibility.DistortionIntensity = a.DistortionIntensity.Default;
            s.Accessibility.HallucinationTellStrength = a.HallucinationTellStrength.Default;
            s.Accessibility.ScreenShakeIntensity = a.ScreenShakeIntensity.Default;
            s.Accessibility.ReduceFlashing = a.ReduceFlashing;
            s.Accessibility.WhisperTextEnabled = a.WhisperTextEnabled;
            return s;
        }
    }

    /// <summary>Graphics options.</summary>
    public sealed class GraphicsSettings
    {
        /// <summary>Quality preset name (Low, Medium, High, Ultra).</summary>
        [JsonProperty("quality")] public string Quality { get; set; } = "High";
        /// <summary>Resolution width (0 = native).</summary>
        [JsonProperty("width")] public int Width { get; set; }
        /// <summary>Resolution height (0 = native).</summary>
        [JsonProperty("height")] public int Height { get; set; }
        /// <summary>Fullscreen mode: exclusive, borderless, windowed.</summary>
        [JsonProperty("fullscreen")] public string Fullscreen { get; set; } = "borderless";
        /// <summary>VSync on.</summary>
        [JsonProperty("vsync")] public bool VSync { get; set; } = true;
        /// <summary>Frame cap (0 = none).</summary>
        [JsonProperty("fps_cap")] public int FpsCap { get; set; } = 0;
        /// <summary>Gamma/brightness 0.5..1.5.</summary>
        [JsonProperty("brightness")] public double Brightness { get; set; } = 1.0;
    }

    /// <summary>Audio volumes 0..1.</summary>
    public sealed class AudioSettings
    {
        /// <summary>Master.</summary>
        [JsonProperty("master")] public double Master { get; set; } = 1.0;
        /// <summary>Music.</summary>
        [JsonProperty("music")] public double Music { get; set; } = 0.8;
        /// <summary>Sound effects.</summary>
        [JsonProperty("sfx")] public double Sfx { get; set; } = 1.0;
        /// <summary>Ambience.</summary>
        [JsonProperty("ambience")] public double Ambience { get; set; } = 0.9;
        /// <summary>Voice (for later VO).</summary>
        [JsonProperty("voice")] public double Voice { get; set; } = 1.0;
    }

    /// <summary>Accessibility options (MECHANICS 5.8).</summary>
    public sealed class AccessibilitySettings
    {
        /// <summary>Sanity distortion strength 0..1.</summary>
        [JsonProperty("distortion_intensity")] public double DistortionIntensity { get; set; } = 1.0;
        /// <summary>Remove Hue flashes and strobing.</summary>
        [JsonProperty("reduce_flashing")] public bool ReduceFlashing { get; set; }
        /// <summary>Show whisper text in the UI.</summary>
        [JsonProperty("whisper_text")] public bool WhisperTextEnabled { get; set; } = true;
        /// <summary>How visible hallucination tells are 0..1.</summary>
        [JsonProperty("hallucination_tell_strength")] public double HallucinationTellStrength { get; set; } = 0.25;
        /// <summary>Screen shake 0..1.</summary>
        [JsonProperty("screen_shake")] public double ScreenShakeIntensity { get; set; } = 1.0;
        /// <summary>Arrow and marker that show the way to the current goal.</summary>
        [JsonProperty("objective_arrow")] public bool ObjectiveArrow { get; set; } = true;
        /// <summary>Subtitle/UI text scale.</summary>
        [JsonProperty("text_scale")] public double TextScale { get; set; } = 1.0;
    }

    /// <summary>A rebound action (Input System control paths).</summary>
    public sealed class KeybindSetting
    {
        /// <summary>Primary binding, e.g. <c>&lt;Keyboard&gt;/q</c>.</summary>
        [JsonProperty("primary")] public string Primary { get; set; }
        /// <summary>Secondary binding or null.</summary>
        [JsonProperty("secondary")] public string Secondary { get; set; }
    }
}
