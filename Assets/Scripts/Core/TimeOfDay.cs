using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Hogwarts
{
    /// <summary>
    /// A light (street lamp, lit window) that only shines as daylight fades. TimeOfDay scales it with how dark it is.
    /// </summary>
    [ExecuteAlways]
    public class NightLight : MonoBehaviour
    {
        public Light lightComponent;
        public float nightIntensity = 10f;
        public float dayFraction = 0f;       // share of nightIntensity left in full daylight
        static readonly List<NightLight> All = new List<NightLight>();
        void OnEnable() { All.Add(this); }
        void OnDisable() { All.Remove(this); }
        public static void Apply(float night)
        {
            foreach (var n in All)
                if (n != null && n.lightComponent != null)
                    n.lightComponent.intensity = n.nightIntensity * Mathf.Lerp(n.dayFraction, 1f, night);
        }
    }

    /// <summary>
    /// Sun, sky and ambient light for an early-November day in Surrey: sunrise about 07:00, sunset about 16:45, the sun never
    /// higher than ~24 degrees and moving from the south-east round to the south-west. Lamps and lit windows fade in at dusk.
    /// </summary>
    public class TimeOfDay : MonoBehaviour
    {
        public const float Sunrise = 7.0f, Sunset = 16.75f, MaxElevation = 24f;
        public Light sun;
        [Range(0f, 24f)] public float hour = 12f;

        static readonly Gradient AmbientColor = MakeGradient(
            (0.00f, new Color(0.05f, 0.06f, 0.10f)),
            (0.25f, new Color(0.10f, 0.11f, 0.15f)),
            (0.50f, new Color(0.44f, 0.47f, 0.52f)),
            (0.75f, new Color(0.20f, 0.20f, 0.24f)),
            (1.00f, new Color(0.05f, 0.06f, 0.10f)));

        static Material skyMat, duskMat;
        static bool skyIsHdri;
        static readonly Dictionary<Material, Color> EmissiveBase = new Dictionary<Material, Color>();
        static readonly string[] GlowMaterials = { "glass_lit", "lamp_glow", "beacon_amber", "net_lit" };

        public static Light CreateSun()
        {
            var go = new GameObject("Sun");
            var l = go.AddComponent<Light>();
            l.type = LightType.Directional;
            l.shadows = LightShadows.Soft;
            l.shadowStrength = 0.9f;   // overcast: soft, never inky
            return l;
        }

        static void EnsureSky()
        {
            if (skyMat == null)
            {
                var hdri = Resources.Load<Texture>("Sky/sky_overcast_soil_2k") ?? Resources.Load<Texture>("Sky/mud_road_puresky") ?? Resources.Load<Texture>("Sky/kloofendal_overcast_puresky");
                var dusk = Resources.Load<Texture>("Sky/sky_qwantani_dusk_1_2k");
                var panoD = Shader.Find("Skybox/Panoramic");
                if (dusk != null && panoD != null)
                {
                    duskMat = new Material(panoD) { name = "HdriSkyDusk" };
                    duskMat.SetTexture("_MainTex", dusk);
                }
                var pano = Shader.Find("Skybox/Panoramic");
                if (hdri != null && pano != null)
                {
                    skyMat = new Material(pano) { name = "HdriSky" };
                    skyMat.SetTexture("_MainTex", hdri);
                    skyIsHdri = true;
                }
                else
                {
                    var proc = Shader.Find("Skybox/Procedural");
                    if (proc == null) return;
                    skyMat = new Material(proc) { name = "ProceduralSky" };
                    skyMat.SetFloat("_SunSize", 0.03f);
                    skyMat.SetColor("_SkyTint", new Color(0.50f, 0.52f, 0.58f));
                }
            }
            RenderSettings.skybox = skyMat;
        }

        // Thin-cloud overcast by day, slate dusk once the sun is nearly down.
        static Material ActiveSky(float elevation) => (duskMat != null && elevation < 6f) ? duskMat : skyMat;

        void OnValidate() { Apply(); }
        void Start() { Apply(); }
        public void SetHour(float h) { hour = Mathf.Repeat(h, 24f); Apply(); }

        /// <summary>Sun elevation in degrees for an hour (negative at night).</summary>
        public static float Elevation(float h)
        {
            float f = (h - Sunrise) / (Sunset - Sunrise);
            if (f >= 0f && f <= 1f) return MaxElevation * Mathf.Sin(f * Mathf.PI);
            return -10f;
        }

        public void Apply()
        {
            if (sun == null) return;
            EnsureSky();
            RenderSettings.sun = sun;

            float h = Mathf.Repeat(hour, 24f);
            float f = Mathf.Clamp01((h - Sunrise) / (Sunset - Sunrise));
            float elevation = Elevation(h);
            float yaw = Mathf.Repeat(270f + 180f * f, 360f);          // light travels west -> north -> east as the sun goes east -> south -> west
            sun.transform.rotation = Quaternion.Euler(Mathf.Max(elevation, -5f), yaw, 0f);

            float up = Mathf.Clamp01(elevation / 14f);                // 0 at the horizon, 1 once the sun is reasonably high
            sun.color = Color.Lerp(new Color(1.0f, 0.52f, 0.28f), new Color(1.0f, 0.92f, 0.80f), Mathf.SmoothStep(0f, 1f, up));
            sun.intensity = elevation > 0f ? Mathf.Lerp(0.3f, 3.4f, Mathf.Clamp01(elevation / 16f)) : 0.0f;

            float day = Mathf.Clamp01(elevation / 10f);
            var active = ActiveSky(elevation);
            if (active != null)
            {
                RenderSettings.skybox = active;
                bool dusk = active == duskMat;
                active.SetFloat("_Exposure", dusk ? Mathf.Lerp(0.55f, 0.9f, day) : Mathf.Lerp(skyIsHdri ? 0.18f : 0.25f, skyIsHdri ? 0.8f : 1.0f, day));
                if (skyIsHdri) active.SetColor("_Tint", dusk ? new Color(0.5f, 0.5f, 0.5f) : Color.Lerp(new Color(0.58f, 0.62f, 0.72f), new Color(0.50f, 0.52f, 0.56f), day));
            }
            if (skyIsHdri)
            {
                RenderSettings.ambientMode = AmbientMode.Skybox;
                RenderSettings.ambientIntensity = Mathf.Lerp(0.8f, 0.85f, day);
                RenderSettings.defaultReflectionMode = DefaultReflectionMode.Skybox;
                DynamicGI.UpdateEnvironment();
            }
            else
            {
                RenderSettings.ambientMode = AmbientMode.Flat;
                RenderSettings.ambientLight = AmbientColor.Evaluate(h / 24f);
            }
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Exponential;
            RenderSettings.fogColor = Color.Lerp(new Color(0.07f, 0.08f, 0.13f), new Color(0.60f, 0.64f, 0.70f), day);
            RenderSettings.fogDensity = 0.0028f;

            // Lamps and lit windows: off in daylight, on as the light fades
            float night = 1f - Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((elevation + 2f) / 12f));
            NightLight.Apply(night);
            ApplyGlow(night);
        }

        // Emissive materials (lit windows, lamp lenses, Belisha globes) glow with the same dusk curve
        static void ApplyGlow(float night)
        {
            if (EmissiveBase.Count == 0)
                foreach (var m in Resources.FindObjectsOfTypeAll<Material>())
                    if (System.Array.IndexOf(GlowMaterials, m.name) >= 0 && m.HasProperty("_EmissionColor"))
                        EmissiveBase[m] = m.GetColor("_EmissionColor");
            foreach (var kv in EmissiveBase)
                if (kv.Key != null)
                {
                    float k = (kv.Key.name == "glass_lit" || kv.Key.name == "net_lit") ? Mathf.Lerp(0.3f, 1f, night) : kv.Key.name == "beacon_amber" ? Mathf.Lerp(0.35f, 1f, night) : Mathf.Lerp(0.0f, 1f, night);
                    kv.Key.SetColor("_EmissionColor", kv.Value * k);
                }
        }

        static Gradient MakeGradient(params (float t, Color c)[] stops)
        {
            var g = new Gradient();
            var keys = new GradientColorKey[stops.Length];
            for (int i = 0; i < stops.Length; i++) keys[i] = new GradientColorKey(stops[i].c, stops[i].t);
            g.SetKeys(keys, new[] { new GradientAlphaKey(1f, 0f), new GradientAlphaKey(1f, 1f) });
            return g;
        }
    }
}
