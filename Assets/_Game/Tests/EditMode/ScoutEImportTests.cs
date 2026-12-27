using System.Linq;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gravivore.Tests.EditMode
{
    public sealed class ScoutEImportTests
    {
        const string Root = "Assets/_Game/Content/ActorProductionV2/";

        [Test]
        public void PrefabResolvesImportedSkinsClipsAndBladeSockets()
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(Root + "Prefabs/Scout_V2.prefab");
            Assert.IsNotNull(prefab);
            var material = AssetDatabase.LoadAssetAtPath<Material>(Root + "Materials/ScoutE.mat");
            Assert.IsNotNull(material);
            foreach (var texture in new[] { "_BaseMap", "_MetallicGlossMap", "_EmissionMap", "_BumpMap", "_OcclusionMap" })
                StringAssert.StartsWith(Root + "Textures/ScoutE_", AssetDatabase.GetAssetPath(material.GetTexture(texture)));
            foreach (var slot in new[] { "_BumpMap", "_OcclusionMap" })
            {
                var path = AssetDatabase.GetAssetPath(material.GetTexture(slot));
                var importer = (TextureImporter)AssetImporter.GetAtPath(path);
                Assert.IsFalse(importer.sRGBTexture, path);
                Assert.AreEqual(slot == "_BumpMap" ? TextureImporterType.NormalMap : TextureImporterType.Default, importer.textureType, path);
            }

            var animator = prefab.GetComponentInChildren<Animator>(true);
            Assert.IsNotNull(animator.avatar);
            Assert.IsFalse(animator.applyRootMotion);
            CollectionAssert.IsSubsetOf(new[] { "Idle", "Run", "Attack", "Hit", "Death" },
                animator.runtimeAnimatorController.animationClips.Select(c => c.name).ToArray());
            var nodes = prefab.GetComponentsInChildren<Transform>(true).Select(t => t.name).ToArray();
            CollectionAssert.IsSubsetOf(new[] { "AttackOrigin_L", "AttackOrigin_R", "L_TOOL", "R_TOOL", "HitCenter" }, nodes);

            var levels = prefab.GetComponentInChildren<LODGroup>(true).GetLODs();
            Assert.AreEqual(3, levels.Length);
            long previous = long.MaxValue;
            for (int i = 0; i < levels.Length; ++i)
            {
                var skin = (SkinnedMeshRenderer)levels[i].renderers.Single();
                Assert.AreEqual("Scout_LOD" + i, skin.name);
                Assert.AreEqual(material, skin.sharedMaterials.Single());
                Assert.AreNotEqual(ShadowCastingMode.Off, skin.shadowCastingMode);
                Assert.IsTrue(skin.receiveShadows);
                Assert.IsNotNull(skin.rootBone);
                Assert.IsTrue(skin.bones.All(b => b != null));
                var mesh = skin.sharedMesh;
                Assert.AreEqual(Root + "Models/Scout_V2.fbx", AssetDatabase.GetAssetPath(mesh));
                Assert.AreEqual(1, mesh.subMeshCount);
                Assert.Greater(mesh.bindposeCount, 0);
                Assert.AreEqual(mesh.bindposeCount, skin.bones.Length);
                long indices = mesh.GetIndexCount(0);
                Assert.Greater(indices, 0L);
                Assert.Less(indices, previous);
                previous = indices;
            }
        }
    }
}
