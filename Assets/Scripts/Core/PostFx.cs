using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Hogwarts
{
    /// <summary>
    /// Builds a global URP post-processing Volume in code: filmic tonemapping, soft bloom, a cool-grey grade, vignette.
    /// Keeps the look consistent across places until a hand-tuned Volume profile replaces it.
    /// </summary>
    public static class PostFx
    {
        public static Volume Create(Camera cam)
        {
            var data = cam.GetUniversalAdditionalCameraData();
            data.renderPostProcessing = true;
            data.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
            data.antialiasingQuality = AntialiasingQuality.High;
            data.renderShadows = true;

            var go = new GameObject("PostFx");
            var vol = go.AddComponent<Volume>();
            vol.isGlobal = true;
            vol.priority = 10;
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            vol.sharedProfile = profile;

            var tone = profile.Add<Tonemapping>(true);
            tone.mode.Override(TonemappingMode.ACES);

            var bloom = profile.Add<Bloom>(true);
            bloom.threshold.Override(1.0f);
            bloom.intensity.Override(0.8f);
            bloom.scatter.Override(0.7f);

            var grade = profile.Add<ColorAdjustments>(true);
            grade.postExposure.Override(1.6f);
            grade.contrast.Override(22f);
            grade.saturation.Override(-8f);   // muted, overcast British palette
            grade.colorFilter.Override(new Color(0.98f, 0.99f, 1.0f));

            var lgg = profile.Add<LiftGammaGain>(true);                       // lifted, cool blacks: a filmic, slightly faded look
            lgg.lift.Override(new Vector4(1f, 1f, 1f, 0f));
            lgg.gamma.Override(new Vector4(1f, 1f, 1f, -0.02f));
            var smh = profile.Add<ShadowsMidtonesHighlights>(true);          // cool shadows, warm highlights: depth without darkening
            smh.shadows.Override(new Vector4(0.90f, 0.95f, 1.06f, 0.0f));
            smh.midtones.Override(new Vector4(1.0f, 1.0f, 1.0f, 0.0f));
            smh.highlights.Override(new Vector4(1.05f, 1.02f, 0.95f, 0.0f));
            var balance = profile.Add<WhiteBalance>(true);
            balance.temperature.Override(0f);

            var vig = profile.Add<Vignette>(true);
            vig.intensity.Override(0.28f);
            vig.smoothness.Override(0.5f);

            var grain = profile.Add<FilmGrain>(true);
            grain.type.Override(FilmGrainLookup.Thin1);
            grain.intensity.Override(0.15f);

            return vol;
        }
    }
}
