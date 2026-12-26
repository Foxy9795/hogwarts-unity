using UnityEngine;

namespace Hogwarts
{
    /// <summary>
    /// Harry: an 11-year-old built with MPFB (CC0) on the "game engine" rig. Locomotion clips (idle, walk, run, air) are authored in
    /// Blender (tools/blender/harry_anim.py) and played through an Animator blend tree driven by Speed (0..1) and Air.
    /// </summary>
    public class HarryModel : MonoBehaviour
    {
        public const float TargetHeight = 1.42f;

        Animator anim;
        Renderer[] renderers;
        Renderer shoes;
        Transform rig, headBone, ballL, ballR;
        float ballRest = float.NaN;
        float speed, groundOffset;
        bool grounded = true;
        public const float HeadScale = 1.22f;     // children have proportionally bigger heads: Harry reads as 11, not 15

        public static HarryModel Build(Transform parent)
        {
            var go = new GameObject("Model");
            go.transform.SetParent(parent, false);
            var m = go.AddComponent<HarryModel>();
            var prefab = Resources.Load<GameObject>("Characters/Harry");
            if (prefab == null) { Debug.LogError("[Harry] Resources/Characters/Harry.fbx missing; run tools/blender/harry.py"); return m; }
            var body = Instantiate(prefab, go.transform, false);
            body.name = "HarryRig";
            m.rig = body.transform;
            m.Fit(body);
            m.headBone = Find(body.transform, "Head") ?? Find(body.transform, "head");
            m.ballL = Find(body.transform, "LeftToeBase") ?? Find(body.transform, "ball_l");
            m.ballR = Find(body.transform, "RightToeBase") ?? Find(body.transform, "ball_r");
            if (m.ballL != null && m.ballR != null)
                m.ballRest = Mathf.Min(m.ballL.position.y, m.ballR.position.y) - parent.position.y;   // bind pose, right after Fit: height of the toe bone above the sole
            foreach (var r in body.GetComponentsInChildren<Renderer>()) if (r.name.ToLowerInvariant().Contains("shoes")) m.shoes = r;
            if (!body.TryGetComponent(out m.anim)) m.anim = body.AddComponent<Animator>();
            m.anim.applyRootMotion = false;
            m.anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            var ctrl = Resources.Load<RuntimeAnimatorController>("Characters/HarryAnimator");
            if (ctrl != null) m.anim.runtimeAnimatorController = ctrl;
            else Debug.LogWarning("[Harry] HarryAnimator missing; run Hogwarts > Rebuild Art");
            m.AddContactShadow(go.transform);
            return m;
        }

        // Soft dark disc under the feet so Harry sits on the ground instead of floating.
        void AddContactShadow(Transform t)
        {
            const int N = 64;
            var tex = new Texture2D(N, N, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp };
            for (int y = 0; y < N; y++)
                for (int x = 0; x < N; x++)
                {
                    float d = Vector2.Distance(new Vector2(x, y), new Vector2(N / 2f, N / 2f)) / (N / 2f);
                    tex.SetPixel(x, y, new Color(0, 0, 0, Mathf.Clamp01(1f - d) * 0.55f));
                }
            tex.Apply();
            var q = GameObject.CreatePrimitive(PrimitiveType.Quad);
            Destroy(q.GetComponent<Collider>());
            q.name = "ContactShadow";
            q.transform.SetParent(t, false);
            q.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
            q.transform.localPosition = new Vector3(0f, 0.02f, 0f);
            q.transform.localScale = new Vector3(0.9f, 0.9f, 1f);
            var mat = new Material(Shader.Find("Sprites/Default")) { mainTexture = tex };
            q.GetComponent<Renderer>().sharedMaterial = mat;
        }

        public void SetVisible(bool v) { if (renderers != null) foreach (var r in renderers) r.enabled = v; }

        public void SetMotion(float speed01, bool grounded)
        {
            if (anim == null || anim.runtimeAnimatorController == null) return;
            speed = Mathf.MoveTowards(speed, speed01, Time.deltaTime * 4f);
            anim.SetFloat("Speed", speed);
            anim.SetBool("Air", !grounded);
            this.grounded = grounded;
        }

        static Transform Find(Transform t, string n)
        {
            if (t.name == n) return t;
            for (int i = 0; i < t.childCount; i++) { var r = Find(t.GetChild(i), n); if (r != null) return r; }
            return null;
        }

        /// <summary>Edit-mode screenshots: the skinned meshes do not re-skin without a player-loop tick, so force it.</summary>
        public void ForceReskin()
        {
            if (rig == null) return;
            foreach (var smr in rig.GetComponentsInChildren<SkinnedMeshRenderer>())
            {
                smr.forceMatrixRecalculationPerRender = true;
                smr.enabled = false;
                smr.enabled = true;
            }
        }

        public string DebugBones()
        {
            string P(string n) { var t = Find(rig, n); return t == null ? n + "=null" : n + "=" + (t.position - transform.parent.position).ToString("F2"); }
            return P("pelvis") + " " + P("thigh_l") + " " + P("calf_l") + " " + P("foot_l") + " " + P("thigh_r") + " " + P("foot_r") + " " + P("head");
        }

        /// <summary>Apply proportions and plant the soles on the ground. snap = jump straight there (screenshots, teleports).</summary>
        public void Calibrate(bool snap)
        {
            if (headBone != null) headBone.localScale = Vector3.one * HeadScale;
            if (rig == null || ballL == null || ballR == null || float.IsNaN(ballRest)) return;
            float ground = transform.parent.position.y;
            float err = ground + ballRest - 0.03f - Mathf.Min(ballL.position.y, ballR.position.y);   // 3 cm: the toe bone sits inside the sole   // positive: the feet are below where the soles should be... negative: floating
            if (Mathf.Abs(err) > 0.4f) return;
            float step = snap ? err : err * 0.35f;
            if (snap) Debug.Log($"[Harry] calibrate: ground {ground:0.000} ball {Mathf.Min(ballL.position.y, ballR.position.y):0.000} rest {ballRest:0.000} err {err:0.000}");
            rig.position += Vector3.up * step;
        }

        void LateUpdate()
        {
            if (!Application.isPlaying) return;
            if (grounded) Calibrate(false); else if (headBone != null) headBone.localScale = Vector3.one * HeadScale;
        }

        // Scale to TargetHeight and stand the feet on the controller's base.
        void Fit(GameObject body)
        {
            renderers = body.GetComponentsInChildren<Renderer>();
            foreach (var smr in body.GetComponentsInChildren<SkinnedMeshRenderer>()) smr.updateWhenOffscreen = true;
            Bounds b = GetBounds(body);
            float s = TargetHeight / Mathf.Max(0.1f, b.size.y);
            body.transform.localScale = Vector3.Scale(body.transform.localScale, new Vector3(s * 0.93f, s, s));   // a touch narrower: a thin boy, not a stocky one
            b = GetBounds(body);
            body.transform.position += Vector3.up * (transform.parent.position.y - b.min.y);
        }

        static Bounds GetBounds(GameObject body)
        {
            var rs = body.GetComponentsInChildren<Renderer>();
            var b = rs[0].bounds;
            foreach (var r in rs) b.Encapsulate(r.bounds);
            return b;
        }
    }
}
