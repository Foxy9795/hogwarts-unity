using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Hogwarts.EditorTools
{
    /// <summary>Adds a Screen Space Ambient Occlusion renderer feature to the URP renderers so houses, kerbs, cars and feet sit on the ground.</summary>
    public static class EnsureSsao
    {
        public static void Run()
        {
            foreach (var path in new[] { "Assets/Settings/PC_Renderer.asset", "Assets/Settings/Mobile_Renderer.asset" })
            {
                var data = AssetDatabase.LoadAssetAtPath<ScriptableRendererData>(path);
                if (data == null) continue;
                bool has = false;
                foreach (var f in data.rendererFeatures) if (f is ScreenSpaceAmbientOcclusion) has = true;
                if (has) continue;
                var feat = ScriptableObject.CreateInstance<ScreenSpaceAmbientOcclusion>();
                feat.name = "SSAO";
                AssetDatabase.AddObjectToAsset(feat, data);
                var so = new SerializedObject(data);
                var list = so.FindProperty("m_RendererFeatures");
                list.arraySize++;
                list.GetArrayElementAtIndex(list.arraySize - 1).objectReferenceValue = feat;
                var map = so.FindProperty("m_RendererFeatureMap");
                map.arraySize++;
                map.GetArrayElementAtIndex(map.arraySize - 1).longValue = 0;
                so.ApplyModifiedProperties();
                EditorUtility.SetDirty(data);
                Debug.Log("[Hogwarts] SSAO added to " + path);
            }
            AssetDatabase.SaveAssets();
        }
    }
}
