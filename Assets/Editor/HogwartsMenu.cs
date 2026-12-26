using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Hogwarts.EditorTools
{
    /// <summary>
    /// Editor automation. Also usable headless:
    ///   Unity.exe -batchmode -quit -projectPath . -executeMethod Hogwarts.EditorTools.HogwartsMenu.CreateBootstrapScene
    ///   Unity.exe -batchmode -quit -projectPath . -executeMethod Hogwarts.EditorTools.HogwartsMenu.FloorScanBatch
    /// </summary>
    public static class HogwartsMenu
    {
        const string ScenePath = "Assets/Scenes/Bootstrap.unity";

        [MenuItem("Hogwarts/Create Bootstrap Scene")]
        public static void CreateBootstrapScene()
        {
            Directory.CreateDirectory("Assets/Scenes");
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var go = new GameObject("GameBootstrap");
            go.AddComponent<Hogwarts.GameBootstrap>();
            go.AddComponent<Hogwarts.TourCamera>();
            EditorSceneManager.SaveScene(scene, ScenePath);

            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            AssetDatabase.SaveAssets();
            Debug.Log("[Hogwarts] Created " + ScenePath);
        }

        [MenuItem("Hogwarts/Run Tour On Next Play (toggle)")]
        public static void ToggleTour()
        {
            bool on = !EditorPrefs.GetBool("Hogwarts.RunTour", false);
            EditorPrefs.SetBool("Hogwarts.RunTour", on);
            Debug.Log("[Hogwarts] Tour on play: " + (on ? "ON" : "OFF"));
        }

        [MenuItem("Hogwarts/Floor Scan (build world and probe spawns)")]
        public static void FloorScanMenu() { RunFloorScan(); }

        // Batch entry point: non-zero exit code on failure so CI / scripts can detect it.
        public static void FloorScanBatch()
        {
            int failures = RunFloorScan();
            EditorApplication.Exit(failures == 0 ? 0 : 1);
        }

        static int RunFloorScan()
        {
            // Build the world in a throwaway scene, scan, then discard it.
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var go = new GameObject("FloorScanWorld");
            var loader = go.AddComponent<Hogwarts.WorldLoader>();
            List<string> failures;
            try
            {
                loader.Load();
                Physics.SyncTransforms();
                failures = Hogwarts.FloorScan.Run(loader.World);
            }
            catch (Exception e)
            {
                Debug.LogError("[FloorScan] " + e);
                return 1;
            }

            foreach (var f in failures) Debug.LogError("[FloorScan] " + f);
            Debug.Log($"[FloorScan] {(failures.Count == 0 ? "PASS" : "FAIL")} ({failures.Count} problems)");
            return failures.Count;
        }
    }
}
