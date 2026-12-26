using System.Collections.Generic;
using System.Linq;
using UnityEditor.Animations;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Hogwarts.EditorTools
{
    /// <summary>
    /// Turns Assets/Art/Textures/&lt;id&gt;/ into URP Lit materials named &lt;id&gt;, defines the plain (colour-only) materials the
    /// Blender generators reference, applies import settings, and assigns materials to imported models by name.
    /// Blender UVs are in metres, so tiling is 1 / (texture size in metres).
    /// </summary>
    public class HogwartsMaterials : AssetPostprocessor
    {
        public override uint GetVersion() { return 4; }

        const string TexRoot = "Assets/Art/Textures";
        const string MatRoot = "Assets/Art/Materials";

        // Real-world size in metres of one texture repeat. Tune by eye.
        static readonly Dictionary<string, float> TileMetres = new Dictionary<string, float>
        {
            { "red_brick_03", 1.6f }, { "roof_slates_03", 1.4f }, { "asphalt_04", 4.0f }, { "asphalt031", 3.5f }, { "road007", 3.5f }, { "grass005", 2.6f }, { "cat_fur", 2.5f }, { "lawn_grass", 5.5f }, { "grass004", 2.6f }, { "bricks097", 1.4f }, { "bricks085", 0.5f }, { "bricks092", 1.4f }, { "bricks059", 1.4f }, { "bricks075a", 1.4f }, { "roofingtiles013a", 1.8f }, { "roofingtiles014a", 1.8f }, { "roofingtiles012a", 1.8f }, { "roofingtiles014b", 1.8f }, { "yellow_brick", 1.6f }, { "brown_brick_02", 1.6f }, { "red_bricks_04", 1.8f }, { "grey_plaster_03", 2.5f }, { "clay_roof_tiles_03", 1.5f }, { "bark_brown_01", 1.2f }, { "wood_planks_grey", 1.6f }, { "concrete_pavement", 2.0f },
            { "leafy_grass", 3.0f }, { "white_plaster_02", 3.0f }, { "wood_planks_dirt", 2.0f }, { "cobblestone_floor_01", 2.0f },
            { "old_stone_wall", 3.0f }, { "roof_tiles_14", 2.0f }, { "medieval_red_brick", 2.0f }, { "grey_roof_tiles", 2.0f },
            { "plastered_wall_02", 3.0f }, { "painted_worn_brick", 2.0f },
        };

        static readonly Dictionary<string, Color> Tints = new Dictionary<string, Color>
        {
            { "plastered_wall_02", new Color(0.78f, 0.74f, 0.68f) }, { "white_plaster_02", new Color(0.80f, 0.78f, 0.72f) },
            { "grey_plaster_03", new Color(0.76f, 0.76f, 0.74f) }, { "grey_roof_tiles", new Color(0.50f, 0.50f, 0.54f) },
            { "painted_worn_brick", new Color(0.85f, 0.80f, 0.74f) }, { "concrete_pavement", new Color(0.98f, 1.12f, 1.2f) }, { "grass005", new Color(0.88f, 0.94f, 0.82f) }, { "lawn_grass", new Color(0.88f, 0.94f, 0.82f) }, { "roofingtiles013a", new Color(2.0f, 1.95f, 1.75f) }, { "asphalt031", new Color(1.0f, 0.96f, 0.84f) },
        };

        struct Plain { public string hex; public float smooth, metal; public string emission; public float emissionIntensity; }

        static readonly Dictionary<string, Plain> PlainMats = new Dictionary<string, Plain>
        {
            { "paint_cream",  new Plain { hex = "#b2a98f", smooth = 0.35f } },
            { "door_green",   new Plain { hex = "#2c4636", smooth = 0.45f } },
            { "door_blue",    new Plain { hex = "#27364f", smooth = 0.45f } },
            { "door_red",     new Plain { hex = "#6a2724", smooth = 0.45f } },
            { "door_black",   new Plain { hex = "#1a1a1c", smooth = 0.5f } },
            { "brass",        new Plain { hex = "#a88a3a", smooth = 0.7f, metal = 0.9f } },
            { "iron_black",   new Plain { hex = "#1b1b1d", smooth = 0.45f, metal = 0.6f } },
            { "stone_trim",   new Plain { hex = "#a8a395", smooth = 0.2f } },
            { "roof_ridge",   new Plain { hex = "#38383c", smooth = 0.3f } },
            { "chimney_pot",  new Plain { hex = "#9a5a3a", smooth = 0.3f } },
            { "glass",        new Plain { hex = "#5d6e7c", smooth = 0.92f } },
            { "glass_lit",    new Plain { hex = "#7a8b99", smooth = 0.88f, emission = "#e8923c", emissionIntensity = 0.75f } },
            { "lamp_glow",    new Plain { hex = "#6a5a42", smooth = 0.4f, emission = "#ff5e0a", emissionIntensity = 2.0f } },
            { "hedge",        new Plain { hex = "#22381d", smooth = 0.1f } },
            { "foliage",      new Plain { hex = "#35552a", smooth = 0.1f } },
            { "bark",         new Plain { hex = "#3a2e25", smooth = 0.1f } },
            { "fence_wood",   new Plain { hex = "#5a4a3a", smooth = 0.15f } },
            { "soil",         new Plain { hex = "#33281d", smooth = 0.05f } },
            { "beacon_amber", new Plain { hex = "#c86a10", smooth = 0.5f, emission = "#ff8a1a", emissionIntensity = 2.2f } },
            { "cat_tabby",    new Plain { hex = "#8a8174", smooth = 0.1f } },
            { "flower_red",    new Plain { hex = "#a8262c", smooth = 0.3f } },
            { "flower_pink",   new Plain { hex = "#d27b9a", smooth = 0.3f } },
            { "flower_yellow", new Plain { hex = "#d8b52a", smooth = 0.3f } },
            { "flower_white",  new Plain { hex = "#d9d6cc", smooth = 0.3f } },
            { "flower_purple", new Plain { hex = "#6a3a8a", smooth = 0.3f } },
            { "doormat",       new Plain { hex = "#3a2a1c", smooth = 0.05f } },
            { "bin_grey",      new Plain { hex = "#7d8083", smooth = 0.45f, metal = 0.6f } },
            { "cat_eye",       new Plain { hex = "#c8c040", smooth = 0.9f } },
            { "cat_dark",      new Plain { hex = "#4a3c2c", smooth = 0.1f } },
            { "lead_grey",     new Plain { hex = "#5a5d62", smooth = 0.25f, metal = 0.5f } },
            { "airbrick",      new Plain { hex = "#15110e", smooth = 0.1f } },
            { "meter_box",     new Plain { hex = "#c8c3b4", smooth = 0.35f } },
            { "alarm_box",     new Plain { hex = "#b0171c", smooth = 0.4f } },
            { "alarm_blue",    new Plain { hex = "#2a62c8", smooth = 0.5f, emission = "#2a62c8", emissionIntensity = 0.5f } },
            { "aerial",        new Plain { hex = "#8a8c90", smooth = 0.5f, metal = 0.7f } },
            { "glass_net",     new Plain { hex = "#4d5a64", smooth = 0.9f } },
            { "leaf_fall_a",   new Plain { hex = "#a8741f", smooth = 0.15f } },
            { "leaf_fall_b",   new Plain { hex = "#7d4a1a", smooth = 0.15f } },
            { "leaf_fall_c",   new Plain { hex = "#c49a2e", smooth = 0.15f } },
            { "leaf_fall_d",   new Plain { hex = "#5b3a1c", smooth = 0.15f } },
            { "road_patch",    new Plain { hex = "#38393c", smooth = 0.18f } },
            { "drain_grey",    new Plain { hex = "#55575a", smooth = 0.3f, metal = 0.5f } },
            { "pit_gravel",    new Plain { hex = "#3f352b", smooth = 0.05f } },
            { "net_white",     new Plain { hex = "#7f827e", smooth = 0.05f } },
            { "net_lit",       new Plain { hex = "#c4b690", smooth = 0.1f, emission = "#e8b868", emissionIntensity = 0.95f } },
            { "gnome_red",     new Plain { hex = "#b01a1a", smooth = 0.35f } },
            { "gnome_blue",    new Plain { hex = "#2a4f9a", smooth = 0.35f } },
            { "flesh",         new Plain { hex = "#d8a58c", smooth = 0.3f } },
            { "hedge_core",   new Plain { hex = "#34482a", smooth = 0.05f } },
            { "paint_white",  new Plain { hex = "#8d887d", smooth = 0.4f } },
            { "paint_brown",  new Plain { hex = "#46301f", smooth = 0.4f } },
            { "paint_green",  new Plain { hex = "#2a4332", smooth = 0.4f } },
            { "door_cream",   new Plain { hex = "#cdbf9a", smooth = 0.45f } },
            { "door_brown",   new Plain { hex = "#4a3020", smooth = 0.45f } },
            { "curtain_a",    new Plain { hex = "#8a6a5a", smooth = 0.05f } },
            { "curtain_b",    new Plain { hex = "#6a7a6a", smooth = 0.05f } },
            { "curtain_c",    new Plain { hex = "#a89878", smooth = 0.05f } },
            { "curtain_d",    new Plain { hex = "#5a5a78", smooth = 0.05f } },
            { "car_red",      new Plain { hex = "#7a1a1a", smooth = 0.85f, metal = 0.3f } },
            { "car_white",    new Plain { hex = "#b4b4b0", smooth = 0.6f, metal = 0.1f } },
            { "car_black",    new Plain { hex = "#141416", smooth = 0.9f, metal = 0.4f } },
            { "car_blue",     new Plain { hex = "#1f3a68", smooth = 0.85f, metal = 0.3f } },
            { "car_green",    new Plain { hex = "#1d4a35", smooth = 0.85f, metal = 0.3f } },
            { "car_maroon",   new Plain { hex = "#5a1a22", smooth = 0.85f, metal = 0.3f } },
            { "car_silver",   new Plain { hex = "#9a9da3", smooth = 0.85f, metal = 0.6f } },
            { "car_cream",    new Plain { hex = "#d6cdb4", smooth = 0.8f, metal = 0.2f } },
            { "car_trim",     new Plain { hex = "#2a2a2c", smooth = 0.3f } },
            { "car_glass",    new Plain { hex = "#0f1820", smooth = 0.95f } },
            { "headlight",    new Plain { hex = "#d8d8cc", smooth = 0.9f } },
            { "taillight",    new Plain { hex = "#7a1010", smooth = 0.9f } },
            { "tyre",         new Plain { hex = "#141414", smooth = 0.2f } },
            { "hubcap",       new Plain { hex = "#8a8a8c", smooth = 0.7f, metal = 0.8f } },
            { "plate_white",  new Plain { hex = "#d9d6cc", smooth = 0.4f } },
            { "plate_yellow", new Plain { hex = "#d8b630", smooth = 0.4f } },
            { "road_white",   new Plain { hex = "#cfcfc8", smooth = 0.3f } },
            { "tape_cream",   new Plain { hex = "#f2efe6", smooth = 0.35f } },
            { "road_yellow",  new Plain { hex = "#d6b520", smooth = 0.3f } },
            { "lamp_column",  new Plain { hex = "#4c5258", smooth = 0.4f, metal = 0.4f } },
            { "trim_dark",    new Plain { hex = "#2a241f", smooth = 0.3f } },
            { "terracotta",   new Plain { hex = "#8f5236", smooth = 0.25f } },
            { "paver_red",    new Plain { hex = "#7a4a3c", smooth = 0.2f } },
            { "gravel_grey",  new Plain { hex = "#7d7a72", smooth = 0.1f } },
            { "bin_green",    new Plain { hex = "#2a4630", smooth = 0.45f } },
            { "bin_black",    new Plain { hex = "#1d1f21", smooth = 0.4f } },
            { "bin_blue",     new Plain { hex = "#27425f", smooth = 0.45f } },
            { "plastic_white", new Plain { hex = "#b8b6ae", smooth = 0.4f } },
            { "fungus_cap",   new Plain { hex = "#bda77c", smooth = 0.35f } },
            { "fungus_stem",  new Plain { hex = "#dcd6c4", smooth = 0.2f } },
            { "fungus_bracket", new Plain { hex = "#a58a5c", smooth = 0.2f } },
            { "interior_dark", new Plain { hex = "#3a3631", smooth = 0.05f } },
            { "postbox_red",  new Plain { hex = "#74191c", smooth = 0.6f } },
            { "phonebox_red", new Plain { hex = "#a01418", smooth = 0.6f } },
        };

        // ------------------------------------------------------------------ import hooks
        void OnPreprocessTexture()
        {
            if (assetPath.StartsWith("Assets/Resources/Sky/"))
            {
                var si = (TextureImporter)assetImporter;
                si.mipmapEnabled = false; si.wrapMode = TextureWrapMode.Repeat; si.filterMode = FilterMode.Bilinear; si.maxTextureSize = 4096;
                return;
            }
            if (!assetPath.StartsWith("Assets/Art/")) return;
            var ti = (TextureImporter)assetImporter;
            string n = Path.GetFileNameWithoutExtension(assetPath);
            if (n.EndsWith("_nor")) ti.textureType = TextureImporterType.NormalMap;
            else if (n.EndsWith("_mask") || n.EndsWith("_arm") || n.EndsWith("_rough")) ti.sRGBTexture = false;
            ti.maxTextureSize = 2048;
            ti.anisoLevel = 8;
            ti.mipmapEnabled = true;
            ti.textureCompression = TextureImporterCompression.CompressedHQ;
            if (n.StartsWith("leaf_") || n.StartsWith("sign_decal")) { ti.alphaIsTransparency = true; ti.mipMapsPreserveCoverage = true; ti.alphaTestReferenceValue = 0.5f; }
        }

        void OnPreprocessModel()
        {
            if (assetPath.StartsWith("Assets/Resources/Characters/"))
            {
                var ci = (ModelImporter)assetImporter;
                ci.animationType = ModelImporterAnimationType.Generic;
                ci.importCameras = false; ci.importLights = false; ci.importAnimation = true;
                ci.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
                return;
            }
            if (assetPath.StartsWith("Assets/Resources/Cars/") || assetPath.StartsWith("Assets/Resources/Npcs/") || assetPath.StartsWith("Assets/Resources/Props/"))
            {
                var ki = (ModelImporter)assetImporter;
                ki.addCollider = true; ki.importCameras = false; ki.importLights = false; ki.importAnimation = false;
                ki.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
                return;
            }
            if (!assetPath.StartsWith("Assets/Resources/Places/")) return;
            var mi = (ModelImporter)assetImporter;
            mi.addCollider = false;                 // static environment: non-convex mesh colliders are fine
            mi.importCameras = false;
            mi.importLights = false;
            mi.importBlendShapes = false;
            mi.importAnimation = false;
            mi.meshCompression = ModelImporterMeshCompression.Off;
            mi.generateSecondaryUV = false;        // lightmap UVs added later when baking
            mi.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
        }

        // Replace the FBX's embedded materials with the project materials of the same name.
        void OnPostprocessModel(GameObject root)
        {
            if (assetPath.StartsWith("Assets/Resources/Characters/")) { SetupCharacterMaterials(root); return; }
            if (assetPath.Contains("/Props/cat_")) { AssignProjectMaterialsByName(root); return; }
            if (assetPath.StartsWith("Assets/Resources/Cars/") || assetPath.StartsWith("Assets/Resources/Npcs/") || assetPath.StartsWith("Assets/Resources/Props/")) { SetupImportedMaterials(root); return; }
            if (!assetPath.StartsWith("Assets/Resources/Places/")) return;
            int missing = 0;
            foreach (var r in root.GetComponentsInChildren<Renderer>(true))
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] == null) continue;
                    string name = mats[i].name;
                    int dot = name.IndexOf('.');
                    if (dot > 0) name = name.Substring(0, dot);
                    var m = AssetDatabase.LoadAssetAtPath<Material>($"{MatRoot}/{name}.mat");
                    if (m != null) mats[i] = m; else missing++;
                }
                r.sharedMaterials = mats;
            }
            if (missing > 0) Debug.LogWarning($"[Hogwarts] {assetPath}: {missing} material slots had no project material (run Hogwarts > Rebuild Art).");
        }

        // Ready Player Me style Harry: renderer-name key -> texture file (substring) in Harry.fbm, tint, smoothness, cutout, double-sided
        struct CharPart { public string key, tex; public Color tint; public float smooth; public bool clip, twoSided, blend; }
        static readonly CharPart[] CharParts =
        {
            new CharPart { key = "Wolf3D_Hair",            tex = "hair_color",   tint = new Color(0.50f, 0.47f, 0.47f), smooth = 0.14f, clip = true },
            new CharPart { key = "Wolf3D_Head",            tex = "face_texture", tint = new Color(1.0f, 0.93f, 0.88f), smooth = 0.26f },
            new CharPart { key = "Wolf3D_Body",            tex = "",             tint = new Color(0.88f, 0.74f, 0.66f), smooth = 0.30f },
            new CharPart { key = "Wolf3D_Outfit_Top",      tex = "top_D",        tint = new Color(1.0f, 1.0f, 1.0f),   smooth = 0.06f },
            new CharPart { key = "Wolf3D_Outfit_Bottom",   tex = "",             tint = new Color(0.09f, 0.11f, 0.17f), smooth = 0.05f },
            new CharPart { key = "Wolf3D_Outfit_Footwear", tex = "footwear_D",   tint = new Color(0.55f, 0.50f, 0.46f), smooth = 0.25f },
            new CharPart { key = "Wolf3D_Teeth",           tex = "Wolf3D_Teeth", tint = Color.white,                    smooth = 0.5f },
            new CharPart { key = "Wolf3D_Glasses",         tex = "glasses_65",   tint = new Color(0.10f, 0.10f, 0.11f, 0.75f), smooth = 0.35f, blend = true, twoSided = true },
            new CharPart { key = "EyeLeft",                tex = "eye_04_mask",  tint = new Color(0.55f, 0.85f, 0.55f), smooth = 0.85f },
            new CharPart { key = "EyeRight",               tex = "eye_04_mask",  tint = new Color(0.55f, 0.85f, 0.55f), smooth = 0.85f },
            new CharPart { key = "Harry_GlassesTape",      tex = "",             tint = new Color(0.78f, 0.70f, 0.52f),  smooth = 0.4f },
            new CharPart { key = "Harry_Scar",             tex = "",             tint = new Color(0.60f, 0.12f, 0.12f), smooth = 0.3f, twoSided = true },
        };
        const string CharRoot = "Assets/Resources/Characters";

        static Texture2D FindCharTex(string frag)
        {
            if (string.IsNullOrEmpty(frag)) return null;
            foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { CharRoot }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                if (Path.GetFileNameWithoutExtension(path).ToLowerInvariant().Contains(frag.ToLowerInvariant()) && !path.ToLowerInvariant().Contains("_n."))
                    return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            }
            return null;
        }

        static void BuildCharacterMaterials()
        {
            Directory.CreateDirectory(CharRoot + "/Materials");
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            foreach (var p in CharParts)
            {
                string path = $"{CharRoot}/Materials/{p.key}.mat";
                var m = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (m == null) { m = new Material(lit) { name = p.key }; AssetDatabase.CreateAsset(m, path); }
                var tex = FindCharTex(p.tex);
                if (tex == null && !string.IsNullOrEmpty(p.tex)) Debug.LogWarning("[Hogwarts] character texture missing: " + p.tex);
                m.shader = lit;
                m.SetTexture("_BaseMap", tex);
                m.SetColor("_BaseColor", p.tint);
                m.SetFloat("_Smoothness", p.smooth);
                m.SetFloat("_Metallic", 0f);
                if (p.clip)
                {
                    m.SetFloat("_AlphaClip", 1f); m.EnableKeyword("_ALPHATEST_ON");
                    m.SetFloat("_Cutoff", 0.4f); m.SetFloat("_Cull", 0f); m.renderQueue = 2450;
                }
                if (p.twoSided) m.SetFloat("_Cull", 0f);
                if (p.blend)
                {
                    m.SetFloat("_Surface", 1f); m.SetFloat("_Blend", 0f);
                    m.SetFloat("_SrcBlend", 5f); m.SetFloat("_DstBlend", 10f); m.SetFloat("_ZWrite", 0f);
                    m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT"); m.DisableKeyword("_ALPHATEST_ON");
                    m.SetOverrideTag("RenderType", "Transparent"); m.renderQueue = 3000;
                }
                EditorUtility.SetDirty(m);
            }
            AssetDatabase.SaveAssets();
        }

        void SetupCharacterMaterials(GameObject root)
        {
            foreach (var r in root.GetComponentsInChildren<Renderer>(true))
            {
                CharPart? hit = null;
                foreach (var p in CharParts) if (r.name.Contains(p.key)) { hit = p; break; }
                if (hit == null) continue;
                var m = AssetDatabase.LoadAssetAtPath<Material>($"{CharRoot}/Materials/{hit.Value.key}.mat");
                if (m == null) { Debug.LogWarning($"[Hogwarts] no character material for {r.name}; run Hogwarts > Rebuild Art"); continue; }
                var mats = new Material[r.sharedMaterials.Length];
                for (int i = 0; i < mats.Length; i++) mats[i] = m;
                r.sharedMaterials = mats;
            }
        }

        // Clips exported from Blender (idle / walk / run / air) loop, except nothing else needs special handling.
        // Any downloaded model (cars): convert the FBX materials to URP Lit, keep their texture/colour, dark glossy glass.
        void SetupImportedMaterials(GameObject root)
        {
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            var done = new HashSet<Material>();
            foreach (var r in root.GetComponentsInChildren<Renderer>(true))
                foreach (var m in r.sharedMaterials)
                {
                    if (m == null || !done.Add(m)) continue;
                    Texture tex = m.HasProperty("_MainTex") ? m.GetTexture("_MainTex") : null;
                    Color col = m.HasProperty("_Color") ? m.GetColor("_Color") : Color.white;
                    m.shader = lit;
                    if (tex != null) m.SetTexture("_BaseMap", tex);
                    m.SetColor("_BaseColor", col);
                    string n = m.name.ToLowerInvariant();
                    bool glass = n.Contains("glass") || n.Contains("window") || n.Contains("windscreen");
                    if (glass) m.SetColor("_BaseColor", new Color(0.05f, 0.07f, 0.09f));
                    if (n.Contains("leaves") || n.Contains("branch"))
                    {
                        m.SetFloat("_AlphaClip", 1f); m.EnableKeyword("_ALPHATEST_ON"); m.SetFloat("_Cutoff", 0.5f); m.SetFloat("_Cull", 0f);
                        m.renderQueue = 2450; m.SetColor("_BaseColor", new Color(0.80f, 0.72f, 0.46f));   // November: dull, browning leaves (no glow)
                    }
                    bool prop = assetPath.StartsWith("Assets/Resources/Props/");
                    if (prop && !(n.Contains("leaves") || n.Contains("branch"))) m.SetColor("_BaseColor", new Color(0.78f, 0.72f, 0.66f));   // bark: a little darker, never shiny
                    if (prop) { m.SetFloat("_Smoothness", n.Contains("trunk") ? 0.04f : 0.12f); m.SetFloat("_Metallic", 0f); continue; }
                    m.SetFloat("_Smoothness", glass ? 0.95f : (n.Contains("tyre") || n.Contains("tire") || n.Contains("rubber")) ? 0.2f : 0.38f);
                    m.SetFloat("_Metallic", glass ? 0f : (n.Contains("chrome") || n.Contains("metal")) ? 0.9f : 0.05f);
                }
        }

        // Replace embedded FBX materials with the project materials of the same name ('cat_fur', 'cat_eye.001' -> 'cat_eye').
        void AssignProjectMaterialsByName(GameObject root)
        {
            foreach (var r in root.GetComponentsInChildren<Renderer>(true))
            {
                var mats = r.sharedMaterials;
                for (int i = 0; i < mats.Length; i++)
                {
                    if (mats[i] == null) continue;
                    string name = mats[i].name; int dot = name.IndexOf('.'); if (dot > 0) name = name.Substring(0, dot);
                    var m = AssetDatabase.LoadAssetAtPath<Material>($"{MatRoot}/{name}.mat");
                    if (m != null) mats[i] = m;
                }
                r.sharedMaterials = mats;
            }
        }

        void OnPreprocessAnimation()
        {
            if (!assetPath.StartsWith(CharRoot)) return;
            var mi = (ModelImporter)assetImporter;
            var clips = mi.defaultClipAnimations;
            foreach (var c in clips) { c.loopTime = true; c.loopPose = true; }
            mi.clipAnimations = clips;
        }

        static void BuildHarryAnimator()
        {
            string fbx = CharRoot + "/Harry.fbx";
            var clips = AssetDatabase.LoadAllAssetsAtPath(fbx).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__preview__")).ToList();
            AnimationClip Find(string key) { return clips.FirstOrDefault(c => c.name.ToLowerInvariant().EndsWith(key)) ?? clips.FirstOrDefault(c => c.name.ToLowerInvariant().Contains(key)); }
            var idle = Find("idle"); var walk = Find("walk"); var run = Find("run"); var air = Find("air");
            if (idle == null || walk == null || run == null) { Debug.LogWarning("[Hogwarts] Harry clips not found in " + fbx + " (found " + string.Join(",", clips.Select(c => c.name)) + ")"); return; }
            string path = CharRoot + "/HarryAnimator.controller";
            if (File.Exists(path)) AssetDatabase.DeleteAsset(path);
            var ctrl = AnimatorController.CreateAnimatorControllerAtPath(path);
            ctrl.AddParameter("Speed", AnimatorControllerParameterType.Float);
            ctrl.AddParameter("Air", AnimatorControllerParameterType.Bool);
            var loco = ctrl.CreateBlendTreeInController("Locomotion", out BlendTree tree, 0);
            tree.blendType = BlendTreeType.Simple1D;
            tree.blendParameter = "Speed";
            tree.useAutomaticThresholds = false;
            tree.AddChild(idle, 0f);
            tree.AddChild(walk, 0.48f);
            tree.AddChild(run, 1f);
            var sm = ctrl.layers[0].stateMachine;
            if (air != null)
            {
                var st = sm.AddState("Air"); st.motion = air;
                var toAir = loco.AddTransition(st); toAir.AddCondition(AnimatorConditionMode.If, 0, "Air"); toAir.duration = 0.08f; toAir.hasExitTime = false;
                var back = st.AddTransition(loco); back.AddCondition(AnimatorConditionMode.IfNot, 0, "Air"); back.duration = 0.12f; back.hasExitTime = false;
            }
            sm.defaultState = loco;
            AssetDatabase.SaveAssets();
            Debug.Log("[Hogwarts] Harry animator built: " + string.Join(", ", new[] { idle, walk, run, air }.Where(c => c != null).Select(c => c.name)));
        }

                // ------------------------------------------------------------------ build
        [MenuItem("Hogwarts/Rebuild Art (materials + reimport models)")]
        public static void RebuildAll()
        {
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);   // textures must be imported before materials reference them
            Hogwarts.EditorTools.EnsureSsao.Run();
            BuildMaterials();
            AssetDatabase.Refresh();
            BuildCharacterMaterials();
            foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { "Assets/Resources/Places", "Assets/Resources/Characters", "Assets/Resources/Cars", "Assets/Resources/Npcs", "Assets/Resources/Props" }))
                AssetDatabase.ImportAsset(AssetDatabase.GUIDToAssetPath(guid), ImportAssetOptions.ForceUpdate);
            BuildHarryAnimator();
            Debug.Log("[Hogwarts] Art rebuilt.");
        }

        public static void RebuildAllBatch() { RebuildAll(); EditorApplication.Exit(0); }

        static Dictionary<string, float> extraTiles;
        /// <summary>Real-world tile sizes (metres) for the wx_* weathering sets, from Assets/Art/tile_metres.txt (name=metres per line).</summary>
        static float? ExtraTile(string id)
        {
            if (extraTiles == null)
            {
                extraTiles = new Dictionary<string, float>();
                const string path = "Assets/Art/tile_metres.txt";
                if (File.Exists(path))
                    foreach (var line in File.ReadAllLines(path))
                    {
                        int eq = line.IndexOf('=');
                        if (eq > 0 && float.TryParse(line.Substring(eq + 1), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var v))
                            extraTiles[line.Substring(0, eq).Trim()] = v;
                    }
            }
            return extraTiles.TryGetValue(id, out var t) ? t : (float?)null;
        }

        public static void BuildMaterials()
        {
            Directory.CreateDirectory(MatRoot);
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            if (lit == null) { Debug.LogError("URP Lit shader not found"); return; }

            foreach (var dir in Directory.GetDirectories(TexRoot))
            {
                string id = Path.GetFileName(dir);
                var mat = LoadOrCreate(id, lit);
                var diff = Tex(dir, id + "_diff");
                var nor = Tex(dir, id + "_nor");
                var mask = Tex(dir, id + "_mask");
                bool decalCut = id == "sign_decal_lichen", decalBlend = id == "sign_decal_damp" || id == "sign_decal_grime" || id == "sign_decal_blob" || id == "sign_decal_moss" || id == "sign_decal_patch" || id == "sign_decal_track" || id == "sign_decal_stain";
                bool leaf = id.StartsWith("leaf_") || decalCut, signMat = id.StartsWith("sign_") || id == "cat_gen";
                float tile = signMat ? 1f : 1f / (TileMetres.TryGetValue(id, out var m) ? m : (ExtraTile(id) ?? 2f));
                mat.SetTexture("_BaseMap", diff);
                mat.SetColor("_BaseColor", Tints.TryGetValue(id, out var tint) ? tint : Color.white);
                if (nor != null) { mat.SetTexture("_BumpMap", nor); mat.SetFloat("_BumpScale", 1f); mat.EnableKeyword("_NORMALMAP"); }
                if (mask != null)
                {
                    mat.SetTexture("_MetallicGlossMap", mask);
                    mat.SetTexture("_OcclusionMap", mask);
                    mat.SetFloat("_Metallic", 1f);
                    mat.SetFloat("_Smoothness", 1f);
                    mat.SetFloat("_OcclusionStrength", 1f);
                    mat.EnableKeyword("_METALLICSPECGLOSSMAP");
                    mat.EnableKeyword("_OCCLUSIONMAP");
                }
                else mat.SetFloat("_Smoothness", 0.3f);
                if (mask != null) mat.SetFloat("_Smoothness", id.Contains("roof") ? 0.38f : id.Contains("brick") ? 0.55f : id.Contains("asphalt") || id.Contains("road") ? 0.65f : id.Contains("grass") ? 0.35f : 1f);
                float tileV = (id.StartsWith("wx_") && diff != null && diff.height > 0) ? tile * diff.width / (float)diff.height : tile;   // non-square photos keep their proportions
                mat.SetTextureScale("_BaseMap", new Vector2(tile, tileV));
                mat.SetTextureScale("_BumpMap", new Vector2(tile, tileV));
                mat.SetTextureScale("_MetallicGlossMap", new Vector2(tile, tileV));
                mat.SetTextureScale("_OcclusionMap", new Vector2(tile, tileV));
                if (leaf)
                {
                    mat.SetFloat("_AlphaClip", 1f);
                    mat.EnableKeyword("_ALPHATEST_ON");
                    mat.SetFloat("_Cutoff", 0.5f);
                    mat.SetFloat("_Cull", 0f);                    // double-sided leaves
                    mat.SetFloat("_Smoothness", 0.25f);
                    mat.renderQueue = 2450;
                    mat.SetOverrideTag("RenderType", "TransparentCutout");
                    mat.SetTextureScale("_BaseMap", Vector2.one);
                    if (id == "leaf_grass") mat.SetColor("_BaseColor", new Color(0.58f, 0.66f, 0.46f));   // darker, matching the lawn
                    if (decalCut) { mat.SetFloat("_Smoothness", 0.2f); mat.SetColor("_BaseColor", new Color(0.86f, 0.9f, 0.8f)); }
                    if (id == "leaf_hedge2") { mat.SetFloat("_Smoothness", 0.3f); mat.SetColor("_BaseColor", new Color(0.78f, 0.88f, 0.70f)); mat.SetFloat("_Cutoff", 0.45f); }
                    if (id == "leaf_hedge") mat.SetFloat("_Cull", 2f);   // single-sided: the mesh carries real back faces
                    if (id == "leaf_hedge") mat.SetColor("_BaseColor", new Color(0.56f, 0.62f, 0.48f));   // dark olive privet, not lime
                }
                else if (!signMat)
                {
                    var macro = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Detail/macro_noise.png");
                    if (macro != null)
                    {
                        mat.SetTexture("_DetailAlbedoMap", macro);
                        mat.SetFloat("_DetailAlbedoMapScale", 1f);
                        mat.SetTextureScale("_DetailAlbedoMap", new Vector2(0.085f, 0.085f)); // one blotch ~ 12 m
                        mat.EnableKeyword("_DETAIL_MULX2");
                    }
                }
                if (id.StartsWith("wx_metal_garage") || id.StartsWith("wx_door") || id.StartsWith("wx_wood") || id.StartsWith("wx_fence")) { mat.SetFloat("_Metallic", 0f); mat.SetFloat("_Smoothness", id.StartsWith("wx_metal") ? 0.38f : 0.18f); mat.SetColor("_BaseColor", Color.white); }
                if (id.StartsWith("wx_metal_galvanised")) { mat.SetFloat("_Metallic", 0.55f); mat.SetFloat("_Smoothness", 0.42f); }
                if (id.StartsWith("wx_grass_")) mat.SetColor("_BaseColor", new Color(1.3f, 1.35f, 1.05f));
                if (id == "wx_concrete_stained") mat.SetColor("_BaseColor", new Color(0.66f, 0.66f, 0.64f));
                if (id.StartsWith("wx_brick_")) mat.SetColor("_BaseColor", new Color(0.97f, 0.95f, 0.93f));            // bricks as photographed read a touch hot under this grade
                if (id.StartsWith("wx_slab_") || id.StartsWith("wx_block_") || id.StartsWith("wx_herringbone")) mat.SetColor("_BaseColor", new Color(0.92f, 0.92f, 0.92f));
                if (id.StartsWith("wx_tarmac") || id.StartsWith("wx_road")) mat.SetColor("_BaseColor", new Color(0.88f, 0.88f, 0.88f));
                if (decalBlend)
                {
                    mat.SetFloat("_Surface", 1f); mat.SetFloat("_Blend", 0f); mat.SetFloat("_SrcBlend", 5f); mat.SetFloat("_DstBlend", 10f);
                    mat.SetFloat("_ZWrite", 0f); mat.SetFloat("_Cull", 0f); mat.SetFloat("_Smoothness", 0f);
                    mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT"); mat.renderQueue = 3000; mat.SetOverrideTag("RenderType", "Transparent");
                }
                if (id == "sign_decal_moss" || id == "sign_decal_patch") mat.SetColor("_BaseColor", new Color(0.9f, 0.9f, 0.9f, 0.72f));   // moss is translucent at its edges
                if (decalCut || decalBlend || id == "leaf_hedge" || id == "leaf_hedge2") mat.SetShaderPassEnabled("ShadowCaster", false);   // hedge cards must not speckle each other with shadow
                if (id == "cat_gen") { mat.SetFloat("_Smoothness", 0.12f); mat.SetFloat("_Metallic", 0f); }
                EditorUtility.SetDirty(mat);
            }

            foreach (var kv in PlainMats)
            {
                var mat = LoadOrCreate(kv.Key, lit);
                var p = kv.Value;
                mat.SetColor("_BaseColor", ColorUtil.Hex(p.hex, Color.magenta));
                mat.SetFloat("_Smoothness", p.smooth);
                mat.SetFloat("_Metallic", p.metal);
                if (p.emission != null)
                {
                    mat.EnableKeyword("_EMISSION");
                    mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
                    mat.SetColor("_EmissionColor", ColorUtil.Hex(p.emission, Color.white) * p.emissionIntensity);
                }
                EditorUtility.SetDirty(mat);
            }
            AssetDatabase.SaveAssets();
        }

        static Material LoadOrCreate(string name, Shader shader)
        {
            string path = $"{MatRoot}/{name}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                mat = new Material(shader) { name = name };
                AssetDatabase.CreateAsset(mat, path);
            }
            return mat;
        }

        static Texture2D Tex(string dir, string stem)
        {
            foreach (var ext in new[] { "png", "jpg" })
            {
                string path = $"{dir.Replace('\\', '/')}/{stem}.{ext}";
                var t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                if (t == null && File.Exists(path))
                {
                    AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
                    t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                }
                if (t != null) return t;
            }
            return null;
        }

        // True when a texture material is missing or lost its base texture (e.g. it was built before the texture finished importing).
        static bool MaterialsNeedRebuild()
        {
            if (!Directory.Exists(TexRoot)) return false;
            foreach (var dir in Directory.GetDirectories(TexRoot))
            {
                string id = Path.GetFileName(dir);
                var m = AssetDatabase.LoadAssetAtPath<Material>($"{MatRoot}/{id}.mat");
                if (m == null || (m.HasProperty("_BaseMap") && m.GetTexture("_BaseMap") == null)) return true;
            }
            return !File.Exists("Assets/Resources/Characters/HarryAnimator.controller");
        }

        // A model that was written by Blender while Unity was importing it can end up half imported (missing walls).
        // Remember the file timestamp of every model Unity imported and force a fresh import when it changes.
        static void ReimportStaleModels()
        {
            foreach (var root in new[] { "Assets/Resources/Places", "Assets/Resources/Characters", "Assets/Resources/Cars", "Assets/Resources/Npcs", "Assets/Resources/Props" })
            {
                if (!Directory.Exists(root)) continue;
                foreach (var f in Directory.GetFiles(root, "*.fbx"))
                {
                    string path = f.Replace('\\', '/');
                    string key = "Hogwarts.imported." + path;
                    string stamp = File.GetLastWriteTimeUtc(path).Ticks.ToString();
                    if (EditorPrefs.GetString(key, "") == stamp) continue;
                    AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
                    EditorPrefs.SetString(key, stamp);
                    Debug.Log("[Hogwarts] re-imported " + path);
                }
            }
        }

        [MenuItem("Hogwarts/Reimport All Models (fix missing walls)")]
        public static void ReimportAllModels()
        {
            foreach (var root in new[] { "Assets/Resources/Places", "Assets/Resources/Characters", "Assets/Resources/Cars", "Assets/Resources/Npcs", "Assets/Resources/Props" })
                foreach (var f in Directory.GetFiles(root, "*.fbx"))
                    EditorPrefs.DeleteKey("Hogwarts.imported." + f.Replace('\\', '/'));
            ReimportStaleModels();
        }

        [InitializeOnLoadMethod]
        static void AutoBuildOnce()
        {
            EditorApplication.delayCall += () =>
            {
                if (EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling || EditorApplication.isUpdating) return;
                if (MaterialsNeedRebuild()) RebuildAll();
                ReimportStaleModels();
            };
        }
    }
}
