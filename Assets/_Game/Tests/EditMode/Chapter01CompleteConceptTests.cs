using System;
using System.Linq;
using Gravivore.Editor.VisualIntegration;
using Gravivore.Gameplay.World;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Gravivore.Tests.EditMode
{
    public sealed class Chapter01CompleteConceptTests
    {
        [Test] public void BreakwaterPackingTracksBoundSurfacesAndRejectsOrphanedTextures()
        {
            var required = Chapter01BlueprintWorldBuildAudit.RequiredResourcePaths();
            var deps = AssetDatabase.GetDependencies(Chapter01BlueprintWorldBuilder.ScenePath, true);
            var installations = Chapter01CompleteConceptBuilder.Models.Select(Chapter01CompleteConceptBuilder.Prefab)
                .Concat(new[] { CapacitorFieldProofBuilder.Prefab, ConnectedConceptSectorsBuilder.Prefab("CuttingFloor"),
                    ConnectedConceptSectorsBuilder.Prefab("IndustrialTransfer"),
                    Chapter01BlueprintWorldBuilder.Root + "/Prefabs/R1_GateBarrier.prefab" }).ToArray();
            CollectionAssert.IsSubsetOf(installations, deps);
            var materials = installations.SelectMany(path => AssetDatabase.LoadAssetAtPath<GameObject>(path)
                .GetComponentsInChildren<MeshRenderer>(true)).SelectMany(r => r.sharedMaterials).Distinct().ToArray();
            CollectionAssert.AreEquivalent(new[] {
                "BW_Basalt", "BW_Brine", "BW_Clay", "BW_Glacier", "BW_Ink", "BW_Ivory", "BW_Saffron", "BW_Silver",
                "CF_Cold", "CF_Deck", "CF_Graphite", "CF_Hot", "CF_Shell", "CF_Steel",
                "CS_FabricationDeck", "CS_HeatSteel", "CS_PressPaint", "R1_Industrial", "R1_Trim1"
            }, materials.Select(m => m.name));
            var surfaces = new System.Collections.Generic.HashSet<string>(StringComparer.Ordinal);
            foreach (var material in materials)
            {
                surfaces.Add(AssetDatabase.GetAssetPath(material));
                foreach (var slot in new[] { "_BaseMap", "_BumpMap", "_MetallicGlossMap", "_OcclusionMap" })
                    Assert.IsNotNull(material.GetTexture(slot), material.name + " " + slot);
                foreach (var slot in material.GetTexturePropertyNames())
                {
                    var texture = material.GetTexture(slot);
                    if (texture != null && AssetDatabase.Contains(texture))
                        surfaces.Add(AssetDatabase.GetAssetPath(texture));
                }
            }
            CollectionAssert.AreEquivalent(surfaces, required.Where(p => p.EndsWith(".mat", StringComparison.Ordinal)
                || AssetDatabase.LoadAssetAtPath<Texture2D>(p) != null));
            Assert.Contains(CapacitorFieldProofBuilder.Profile, required);
            Assert.Contains(ConnectedConceptSectorsBuilder.Root + "/Textures/CS_IndustrialReflection.asset", required);
            foreach (var suffix in new[] { "BreakwaterEnamel.png", "Rift_BaseColor.jpg", "Rift_Normal.jpg", "Rift_Occlusion.jpg" })
                Assert.Contains(Chapter01CompleteConceptBuilder.Root + "/Textures/" + suffix, required);
            Assert.IsFalse(deps.Contains(Chapter01BlueprintWorldBuilder.Root + "/Textures/R1_Trim2_BaseColor.png"));
        }

        [Test] public void CompleteInstallationsUseMetresOpaquePbrAndSeparateGameplayAuthority()
        {
            Assert.DoesNotThrow(Chapter01CompleteConceptBuilder.ValidateOrThrow);
            foreach(var name in Chapter01CompleteConceptBuilder.Models)
            {
                var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(Chapter01CompleteConceptBuilder.Prefab(name));
                Assert.That(prefab.transform.localScale,Is.EqualTo(Vector3.one));
                Assert.IsEmpty(prefab.GetComponentsInChildren<Collider>(true));Assert.IsEmpty(prefab.GetComponentsInChildren<MonoBehaviour>(true));Assert.IsEmpty(prefab.GetComponentsInChildren<Light>(true));
                foreach(var material in prefab.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials).Distinct())
                {
                    Assert.That(material.renderQueue,Is.LessThanOrEqualTo(2500));Assert.AreEqual("Universal Render Pipeline/Lit",material.shader.name);
                    foreach(var map in new[]{"_BaseMap","_BumpMap","_MetallicGlossMap","_OcclusionMap"})Assert.NotNull(material.GetTexture(map),name+" "+map);
                }
            }
        }
        [Test] public void BreakwaterImportedMeshesAndMaterialSlotsResolveInUnity()
        {
            var files = Chapter01CompleteConceptBuilder.Models.Select(n => Chapter01CompleteConceptBuilder.Prefab(n))
                .Concat(new[] { CapacitorFieldProofBuilder.Prefab, ConnectedConceptSectorsBuilder.Prefab("CuttingFloor"),
                    ConnectedConceptSectorsBuilder.Prefab("IndustrialTransfer") }).Distinct().ToArray();
            Assert.AreEqual(10, files.Length);
            foreach (var file in files)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(file);
                Assert.NotNull(prefab, file);
                var filters = prefab.GetComponentsInChildren<MeshFilter>(true);
                Assert.IsNotEmpty(filters, file);
                foreach (var filter in filters)
                {
                    var mesh = filter.sharedMesh;
                    Assert.NotNull(mesh, file + " " + filter.name);
                    Assert.Greater(mesh.vertexCount, 0, filter.name);
                    var materials = filter.GetComponent<MeshRenderer>().sharedMaterials;
                    Assert.AreEqual(mesh.subMeshCount, materials.Length, filter.name);
                    Assert.IsTrue(materials.All(m => m != null && m.GetTexture("_BaseMap") != null), filter.name);
                }
            }
        }

        [Test] public void EveryChapterRouteSegmentAndStrongObjectiveHasPhysicalClearance()
        {
            var layout=AssetDatabase.LoadAssetAtPath<ChapterWorldLayoutDefinition>(Chapter01BlueprintWorldBuilder.Root+"/Chapter01WorldLayout.asset");
            for(var i=1;i<layout.RoutePointCount;i++)
            {
                var a=layout.GetRoutePoint(i-1);var b=layout.GetRoutePoint(i);var count=Mathf.CeilToInt(Vector3.Distance(a,b)*4);
                for(var j=0;j<=count;j++)Assert.IsTrue(layout.IsClear(Vector3.Lerp(a,b,(float)j/Mathf.Max(1,count)),.65f),"segment "+i+" sample "+j);
            }
            foreach(var p in layout.StrongSpotPositions)Assert.IsTrue(layout.IsClear(p,1));
        }
        [Test] public void FunctionalMajorMassesAreDistinctAndReachableInProductionScene()
        {
            var deps=AssetDatabase.GetDependencies(Chapter01BlueprintWorldBuilder.ScenePath,true);
            var functions=new[]{"repair_mechanisms","deployment_dock","armor_transfer","transport_wrecks","magnetic_installation","containment_core"};
            for(var i=0;i<6;i++)
            {
                var name=Chapter01CompleteConceptBuilder.Models[i];Assert.Contains(Chapter01CompleteConceptBuilder.Model(name),deps);
                var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(Chapter01CompleteConceptBuilder.Prefab(name));
                Assert.IsTrue(prefab.GetComponentsInChildren<MeshRenderer>().Any(r=>r.name.Contains(functions[i])),name+" functional working centre");
            }
            Assert.Contains(CapacitorFieldProofBuilder.Model,deps);Assert.Contains(ConnectedConceptSectorsBuilder.Model("CuttingFloor"),deps);
            Assert.Contains(Chapter01CompleteConceptBuilder.Model("ChapterServiceNetwork"),deps);
        }
    }
}
