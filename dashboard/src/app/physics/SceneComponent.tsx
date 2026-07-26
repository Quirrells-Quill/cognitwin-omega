"use client";

import { useEffect, useRef, useState } from "react";
import * as BABYLON from "@babylonjs/core";
import * as CANNON from "cannon";
import "@babylonjs/core/Physics/physicsEngineComponent";
import { CannonJSPlugin } from "@babylonjs/core/Physics/Plugins/cannonJSPlugin";
import * as GUI from "@babylonjs/gui";

// Bind CANNON globally for Babylon
if (typeof window !== "undefined") {
  (window as any).CANNON = CANNON;
}

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const WS_URL = API_URL.replace(/^http/, "ws") + "/ws/live";

const ROLE_CENTERS: Record<string, BABYLON.Vector3> = {
  "DevOps_Eng": new BABYLON.Vector3(200, 0, 0),
  "Security_Analyst": new BABYLON.Vector3(-200, 0, 0),
  "Jr_Dev": new BABYLON.Vector3(0, 0, 200),
  "HR_Admin": new BABYLON.Vector3(0, 0, -200),
  "System/Server": new BABYLON.Vector3(0, 200, 0),
  "Unknown": new BABYLON.Vector3(0, -200, 0),
};

export default function SceneComponent() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [hudData, setHudData] = useState<any>(null);
  const [globalStats, setGlobalStats] = useState({ connections: 0, activeAssets: 0, integrity: 100 });
  const [blockedActors, setBlockedActors] = useState<string[]>([]);
  const [triageMode, setTriageMode] = useState(false);
  const [activeFilter, setActiveFilter] = useState<"ALL" | "SERVICE_ACCOUNT" | "EDGE_DEVICE" | "CONCEPT_DRIFT">("ALL");
  const sceneRef = useRef<BABYLON.Scene | null>(null);
  const meshesRef = useRef<{ users: Record<string, BABYLON.Mesh>; ghosts: Record<string, BABYLON.Mesh> }>({ users: {}, ghosts: {} });

  useEffect(() => {
    if (!canvasRef.current) return;
    const canvas = canvasRef.current;
    const engine = new BABYLON.Engine(canvas, true, { preserveDrawingBuffer: true, stencil: true });
    
    // ── SCENE & CAMERA ──
    const scene = new BABYLON.Scene(engine);
    sceneRef.current = scene;
    scene.clearColor = new BABYLON.Color4(0.02, 0.02, 0.05, 1);
    
    const camera = new BABYLON.ArcRotateCamera("camera", Math.PI / 4, Math.PI / 3, 600, BABYLON.Vector3.Zero(), scene);
    camera.attachControl(canvas, true);
    camera.wheelPrecision = 20;
    
    const light = new BABYLON.HemisphericLight("light", new BABYLON.Vector3(0, 1, 0), scene);
    light.intensity = 0.7;

    const gl = new BABYLON.GlowLayer("glow", scene);
    gl.intensity = 1.0;

    // ── PHYSICS ENGINE ──
    const physicsPlugin = new CannonJSPlugin(true, 10, CANNON);
    scene.enablePhysics(BABYLON.Vector3.Zero(), physicsPlugin);

    // ── STARFIELD (Deep Space Environment) ──
    const starfield = new BABYLON.ParticleSystem("stars", 5000, scene);
    starfield.particleTexture = new BABYLON.Texture("https://www.babylonjs-playground.com/textures/flare.png", scene);
    starfield.emitter = BABYLON.Vector3.Zero();
    starfield.minEmitBox = new BABYLON.Vector3(-800, -800, -800);
    starfield.maxEmitBox = new BABYLON.Vector3(800, 800, 800);
    starfield.color1 = new BABYLON.Color4(0.8, 0.8, 1.0, 1.0);
    starfield.color2 = new BABYLON.Color4(0.5, 0.5, 0.8, 1.0);
    starfield.colorDead = new BABYLON.Color4(0, 0, 0.2, 0.0);
    starfield.minSize = 0.5;
    starfield.maxSize = 2.5;
    starfield.minLifeTime = 1000;
    starfield.maxLifeTime = 1000;
    starfield.emitRate = 5000;
    starfield.start();

    // ── MATERIALS ──
    const matNormal = new BABYLON.StandardMaterial("matNormal", scene);
    matNormal.emissiveColor = new BABYLON.Color3(0, 1, 0.2);
    
    const matWarning = new BABYLON.StandardMaterial("matWarning", scene);
    matWarning.emissiveColor = new BABYLON.Color3(1, 0.8, 0);

    const matCritical = new BABYLON.StandardMaterial("matCritical", scene);
    matCritical.emissiveColor = new BABYLON.Color3(1, 0, 0);
    
    const matGhost = new BABYLON.StandardMaterial("matGhost", scene);
    matGhost.emissiveColor = new BABYLON.Color3(0.5, 0.5, 0.5);
    matGhost.alpha = 0.3;

    const matResolved = new BABYLON.StandardMaterial("matResolved", scene);
    matResolved.emissiveColor = new BABYLON.Color3(0, 1, 0.5);

    // ── STATE MAPS ──
    const assetMeshes: Record<string, BABYLON.Mesh> = {};
    const userMeshes: Record<string, BABYLON.Mesh> = {};
    const ghostMeshes: Record<string, BABYLON.Mesh> = {};
    meshesRef.current.users = userMeshes;
    meshesRef.current.ghosts = ghostMeshes;

    // ── ELEMENT 6: SYSTEM INTEGRITY CORE ──
    const coreStar = BABYLON.MeshBuilder.CreateSphere("coreStar", { diameter: 40 }, scene);
    const coreMat = new BABYLON.StandardMaterial("coreMat", scene);
    coreMat.emissiveColor = new BABYLON.Color3(1, 1, 0.5);
    coreStar.material = coreMat;
    
    const fetchMetrics = async () => {
      try {
        const res = await fetch(`${API_URL}/metrics/summary`);
        const data = await res.json();
        setGlobalStats(prev => ({ ...prev, integrity: Math.max(0, 100 - (data.aggregate_risk_score * 100)) }));
        
        const risk = data.aggregate_risk_score;
        if (risk > 0.7) {
          coreMat.emissiveColor = new BABYLON.Color3(1, 0, 0);
          gl.intensity = 2.0;
        } else if (risk > 0.4) {
          coreMat.emissiveColor = new BABYLON.Color3(1, 0.5, 0);
          gl.intensity = 1.2;
        } else {
          coreMat.emissiveColor = new BABYLON.Color3(1, 1, 0.5);
          gl.intensity = 0.8;
        }
      } catch (e) {
        console.error(e);
      }
    };
    setInterval(fetchMetrics, 5000);
    fetchMetrics();

    // ── ADVANCED GUI ──
    const advancedTexture = GUI.AdvancedDynamicTexture.CreateFullscreenUI("UI");

    // ── FETCH TOPOLOGY (ASSETS/PLANETS) ──
    const fetchTopology = async () => {
      try {
        const res = await fetch(`${API_URL}/graph/snapshot`);
        const data = await res.json();
        const nodes = data.nodes;
        setGlobalStats(prev => ({ ...prev, activeAssets: nodes.length }));
        
        nodes.forEach((n: any) => {
          if (!assetMeshes[n.data.id]) {
            const planet = BABYLON.MeshBuilder.CreateSphere(n.data.id, { diameter: 8 + (n.data.pagerank_mass * 100) }, scene);
            
            planet.position = new BABYLON.Vector3(
              (Math.random() - 0.5) * 200,
              (Math.random() - 0.5) * 50,
              (Math.random() - 0.5) * 200
            );
            
            planet.material = matNormal;
            planet.physicsImpostor = new BABYLON.PhysicsImpostor(
              planet, BABYLON.PhysicsImpostor.SphereImpostor,
              { mass: 0, restitution: 0.1 }, scene
            );
            assetMeshes[n.data.id] = planet;

            // GUI Tooltip
            const role = n.data.hr_role_cluster || "Unknown";
            const hoverText = new GUI.TextBlock();
            hoverText.text = `${n.data.id}\n[${role}]`;
            hoverText.color = "white";
            hoverText.fontSize = 12;
            hoverText.isVisible = false;
            advancedTexture.addControl(hoverText);
            hoverText.linkWithMesh(planet);
            hoverText.linkOffsetY = -25;

            planet.actionManager = new BABYLON.ActionManager(scene);
            planet.actionManager.registerAction(
              new BABYLON.ExecuteCodeAction(BABYLON.ActionManager.OnPointerOverTrigger, () => { hoverText.isVisible = true; })
            );
            planet.actionManager.registerAction(
              new BABYLON.ExecuteCodeAction(BABYLON.ActionManager.OnPointerOutTrigger, () => { hoverText.isVisible = false; })
            );
          }
        });
      } catch (e) {
        console.error(e);
      }
    };
    fetchTopology();

    // ── SPAWN USER SHIP (ELEMENT 2 & 4 & 6) ──
    const spawnSpaceship = (id: string, material: BABYLON.Material, entityType: string = "user", geoDistance: number = 0) => {
      if (userMeshes[id]) {
        userMeshes[id].material = material;
        return userMeshes[id];
      }
      
      let ship;
      if (entityType === "service_account") {
        ship = BABYLON.MeshBuilder.CreateBox(id, { size: 6 }, scene);
      } else if (entityType === "edge_device") {
        ship = BABYLON.MeshBuilder.CreatePolyhedron(id, { type: 1, size: 4 }, scene);
      } else {
        ship = BABYLON.MeshBuilder.CreateCylinder(id, { diameterTop: 0, diameterBottom: 4, height: 10, tessellation: 4 }, scene);
      }
      
      ship.material = material;
      
      // Use geo_distance_km to place anomalous connections much farther away
      const distanceFactor = geoDistance > 1000 ? Math.min(geoDistance / 10, 800) : 150;
      const angle = Math.random() * Math.PI * 2;
      
      ship.position = new BABYLON.Vector3(
        Math.cos(angle) * distanceFactor,
        100,
        Math.sin(angle) * distanceFactor
      );
      
      ship.physicsImpostor = new BABYLON.PhysicsImpostor(
        ship, 
        entityType === "service_account" ? BABYLON.PhysicsImpostor.BoxImpostor : 
        (entityType === "edge_device" ? BABYLON.PhysicsImpostor.SphereImpostor : BABYLON.PhysicsImpostor.CylinderImpostor),
        { mass: 1, restitution: 0.1, friction: 0.1 }, scene
      );
      
      const trail = new BABYLON.TrailMesh(`trail_${id}`, ship, scene, 0.5, 60, true);
      const trailMat = new BABYLON.StandardMaterial(`trailMat_${id}`, scene);
      trailMat.emissiveColor = (material as BABYLON.StandardMaterial).emissiveColor || new BABYLON.Color3(1, 0, 0);
      trail.material = trailMat;

      ship.metadata = { type: entityType, id: id, currentTarget: null, trail: trail, trailMat: trailMat };
      userMeshes[id] = ship;
      setGlobalStats(prev => ({ ...prev, connections: Object.keys(userMeshes).length }));
      return ship;
    };

    // ── PERMANENT BEAMS & FROZEN SHIPS ──
    const frozenBeams: { [beamKey: string]: BABYLON.Mesh } = {};
    const frozenShips: { [srcId: string]: boolean } = {};

    // ── SPAWN GHOST SHIP (ELEMENT 5) ──
    const spawnGhostShip = async (id: string, realShip: BABYLON.Mesh, isBlocked: boolean) => {
      if (ghostMeshes[id]) {
        const ghost = ghostMeshes[id];
        if (isBlocked && !ghost.metadata.aura) {
          const ghostAura = BABYLON.MeshBuilder.CreateSphere(`aura_${id}`, { diameter: 14 }, scene);
          ghostAura.parent = ghost;
          const auraMat = new BABYLON.StandardMaterial(`auraMat_${id}`, scene);
          auraMat.emissiveColor = new BABYLON.Color3(0, 1, 1);
          auraMat.alpha = 0.5;
          ghostAura.material = auraMat;
          ghost.metadata.aura = ghostAura;
        } else if (!isBlocked && ghost.metadata.aura) {
          ghost.metadata.aura.dispose();
          ghost.metadata.aura = null;
        }
        return;
      }
      try {
        const res = await fetch(`${API_URL}/graph/subject/${id}/paths`);
        const paths = await res.json();
        if (paths.expected_path && paths.expected_path.length > 0) {
          const expectedTargetId = paths.expected_path[0].target_id;
          
          const ghost = BABYLON.MeshBuilder.CreateCylinder(`ghost_${id}`, { diameterTop: 0, diameterBottom: 6, height: 12, tessellation: 4 }, scene);
          ghost.material = matGhost;
          
          // Ghost ship represents normal expected baseline, so it always spawns locally
          const gAngle = Math.random() * Math.PI * 2;
          ghost.position = new BABYLON.Vector3(
            Math.cos(gAngle) * 150,
            100,
            Math.sin(gAngle) * 150
          );
          ghost.physicsImpostor = new BABYLON.PhysicsImpostor(
            ghost, BABYLON.PhysicsImpostor.CylinderImpostor,
            { mass: frozenShips[id] ? 0 : 1, restitution: 0.1 }, scene
          );
          
          const gTrail = new BABYLON.TrailMesh(`gtrail_${id}`, ghost, scene, 0.2, 100, true);
          const gTrailMat = new BABYLON.StandardMaterial(`gtm_${id}`, scene);
          gTrailMat.emissiveColor = new BABYLON.Color3(1, 1, 1);
          gTrailMat.alpha = 0.5;
          gTrail.material = gTrailMat;

          let ghostAura = null;
          if (isBlocked) {
            ghostAura = BABYLON.MeshBuilder.CreateSphere(`aura_${id}`, { diameter: 14 }, scene);
            ghostAura.parent = ghost;
            const auraMat = new BABYLON.StandardMaterial(`auraMat_${id}`, scene);
            auraMat.emissiveColor = new BABYLON.Color3(0, 1, 1);
            auraMat.alpha = 0.5;
            ghostAura.material = auraMat;
          }

          ghost.metadata = { type: "ghost", targetId: expectedTargetId, trail: gTrail, aura: ghostAura };
          ghostMeshes[id] = ghost;
        }
      } catch (e) {
        // Ignore if fails
      }
    };

    // ── EVENT BEAMS (ELEMENT 1) ──
    const drawBeam = (start: BABYLON.Vector3, end: BABYLON.Vector3, isBlocked: boolean, srcId: string, alertId: string) => {
      const beamKey = srcId + "_" + alertId;
      const tube = BABYLON.MeshBuilder.CreateTube("beam_" + beamKey, {
        path: [start, end],
        radius: isBlocked ? 2.0 : 0.5,
        updatable: false
      }, scene);
      
      const mat = new BABYLON.StandardMaterial("beamMat_" + beamKey, scene);
      mat.emissiveColor = isBlocked ? new BABYLON.Color3(1, 0, 0) : new BABYLON.Color3(0, 1, 0);
      mat.alpha = 0.8;
      tube.material = mat;
      
      if (isBlocked) {
        if (frozenBeams[beamKey]) frozenBeams[beamKey].dispose();
        frozenBeams[beamKey] = tube;

        const beamLabel = new GUI.TextBlock();
        beamLabel.text = "ATTACK VECTOR";
        beamLabel.color = "red";
        beamLabel.fontSize = 16;
        beamLabel.fontWeight = "bold";
        advancedTexture.addControl(beamLabel);
        beamLabel.linkWithMesh(tube);
        // Note: we'd normally clean up beamLabel on unfreeze, but the tube gets disposed so the link breaks naturally.

      } else {
        const anim = new BABYLON.Animation("fade", "material.alpha", 30, BABYLON.Animation.ANIMATIONTYPE_FLOAT, BABYLON.Animation.ANIMATIONLOOPMODE_CONSTANT);
        anim.setKeys([{ frame: 0, value: 0.8 }, { frame: 60, value: 0 }]);
        tube.animations.push(anim);
        scene.beginAnimation(tube, 0, 60, false, 1, () => tube.dispose());
      }
    };

    // ── LIVE WEBSOCKET SUBSCRIPTION ──
    let ws: WebSocket | null = null;
    const connectWs = () => {
      ws = new WebSocket(WS_URL);
      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === "new_alert") {
            const d = msg.data;
            const src = d.source_node_id;
            const tgt = d.target_node_id;
            const decision = d.gate_decision;
            const isJiraActive = d.active_jira_ticket === true;
            const entityType = d.entity_type || "user";
            const attackType = d.attack_type;
            
            const isBlocked = decision === "AUTO_BLOCK";
            const shipMat = isBlocked ? matCritical : (decision === "ABSTAIN_ESCALATE" ? matWarning : matNormal);
            
            const geoDistance = d.geo_distance_km || 0;
            const ship = spawnSpaceship(src, shipMat, entityType, geoDistance);
            ship.metadata.currentTarget = tgt;
            
            spawnGhostShip(src, ship, isBlocked);

            if (attackType === "CONCEPT_DRIFT" && !ship.metadata.driftAura) {
              const aura = BABYLON.MeshBuilder.CreateSphere(`cdAura_${src}`, { diameter: 18 }, scene);
              aura.parent = ship;
              const auraMat = new BABYLON.StandardMaterial(`cdAuraMat_${src}`, scene);
              auraMat.emissiveColor = new BABYLON.Color3(1, 0, 0);
              auraMat.alpha = 0.6;
              aura.material = auraMat;
              ship.metadata.driftAura = aura;

              const anim = new BABYLON.Animation("cooling", "material.emissiveColor", 30, BABYLON.Animation.ANIMATIONTYPE_COLOR3, BABYLON.Animation.ANIMATIONLOOPMODE_CONSTANT);
              anim.setKeys([
                 { frame: 0, value: new BABYLON.Color3(1, 0, 0) },
                 { frame: 300, value: new BABYLON.Color3(0, 0.5, 1) } // 10 seconds to cool
              ]);
              const alphaAnim = new BABYLON.Animation("fade", "material.alpha", 30, BABYLON.Animation.ANIMATIONTYPE_FLOAT, BABYLON.Animation.ANIMATIONLOOPMODE_CONSTANT);
              alphaAnim.setKeys([
                 { frame: 0, value: 0.6 },
                 { frame: 300, value: 0.0 }
              ]);
              aura.animations.push(anim, alphaAnim);
              scene.beginAnimation(aura, 0, 300, false, 1, () => {
                 aura.dispose();
                 ship.metadata.driftAura = null;
              });
            }
            
            const targetAsset = assetMeshes[tgt];
            if (targetAsset) {
              if (isJiraActive) {
                // Spawn a space portal!
                const portal = BABYLON.MeshBuilder.CreateTorus("portal_" + src, { diameter: 20, thickness: 1.5, tessellation: 32 }, scene);
                portal.position = targetAsset.position.clone().add(new BABYLON.Vector3(0, 15, 0));
                
                const portalMat = new BABYLON.StandardMaterial("portalMat", scene);
                portalMat.emissiveColor = new BABYLON.Color3(0.8, 0.2, 1.0); // Purple/Pink portal
                portalMat.alpha = 0.6;
                portal.material = portalMat;
                
                // Spin the portal
                scene.onBeforeRenderObservable.add(() => {
                  portal.rotation.x += 0.05;
                  portal.rotation.y += 0.05;
                });
                
                // Animate fade out after 5 seconds
                setTimeout(() => {
                  const anim = new BABYLON.Animation("fade", "material.alpha", 30, BABYLON.Animation.ANIMATIONTYPE_FLOAT, BABYLON.Animation.ANIMATIONLOOPMODE_CONSTANT);
                  anim.setKeys([{ frame: 0, value: 0.6 }, { frame: 60, value: 0 }]);
                  portal.animations.push(anim);
                  scene.beginAnimation(portal, 0, 60, false, 1, () => portal.dispose());
                }, 5000);
              }

              if (isBlocked) {
                targetAsset.material = matCritical;
                frozenShips[src] = true;
                if (ship.physicsImpostor) {
                  ship.physicsImpostor.setMass(0);
                  ship.physicsImpostor.setLinearVelocity(BABYLON.Vector3.Zero());
                  ship.physicsImpostor.setAngularVelocity(BABYLON.Vector3.Zero());
                }
                if (ghostMeshes[src] && ghostMeshes[src].physicsImpostor) {
                  ghostMeshes[src].physicsImpostor!.setMass(0);
                  ghostMeshes[src].physicsImpostor!.setLinearVelocity(BABYLON.Vector3.Zero());
                  ghostMeshes[src].physicsImpostor!.setAngularVelocity(BABYLON.Vector3.Zero());
                }
              }
              drawBeam(ship.position, targetAsset.position, isBlocked, src, d.alert_id);
            }
          } else if (msg.type === "alert_resolved") {
            const srcId = msg.data.subject_id;
            const tgtId = msg.data.target_id;
            const alertId = msg.data.alert_id;
            if (frozenShips[srcId]) {
              delete frozenShips[srcId];
              const ship = userMeshes[srcId];
              if (ship) {
                ship.material = matResolved;
                setTimeout(() => { if(ship.material === matResolved) ship.material = matNormal; }, 3000);
                if (ship.physicsImpostor) {
                  ship.physicsImpostor.setMass(1);
                }
              }
              const ghost = ghostMeshes[srcId];
              if (ghost && ghost.physicsImpostor) {
                ghost.physicsImpostor.setMass(1);
              }
            }
            const beamKey = srcId + "_" + alertId;
            if (frozenBeams[beamKey]) {
              frozenBeams[beamKey].dispose();
              delete frozenBeams[beamKey];
            }
            if (tgtId && assetMeshes[tgtId]) {
              assetMeshes[tgtId].material = matResolved;
              setTimeout(() => { if(assetMeshes[tgtId].material === matResolved) assetMeshes[tgtId].material = matNormal; }, 3000);
            }
          }
        } catch (e) {}
      };
      ws.onclose = () => setTimeout(connectWs, 2000);
    };
    connectWs();

    // ── PHYSICS TICK: GRAVITY (ORBITAL MECHANICS) ──
    scene.onBeforeRenderObservable.add(() => {
      // Spaceships pulled towards their targets
      Object.values(userMeshes).forEach(ship => {
        const tgtId = ship.metadata.currentTarget;
        if (tgtId && assetMeshes[tgtId] && ship.physicsImpostor && !frozenShips[ship.metadata.id]) {
          const asset = assetMeshes[tgtId];
          const dir = asset.position.subtract(ship.position);
          const dist = dir.length();
          if (dist > 30) {
            dir.normalize();
            // Constant gravitational pull
            ship.physicsImpostor.applyForce(dir.scale(100), ship.getAbsolutePosition());
            // Add a small tangent force to create orbits
            const tangent = BABYLON.Vector3.Cross(dir, BABYLON.Vector3.Up()).normalize();
            ship.physicsImpostor.applyForce(tangent.scale(50), ship.getAbsolutePosition());
            
            // Look at target
            ship.lookAt(asset.position, Math.PI / 2);
          }
        }
      });
      
      // Ghost ships pulled towards EXPECTED targets (Element 5)
      Object.values(ghostMeshes).forEach(ghost => {
        const tgtId = ghost.metadata.targetId;
        if (tgtId && assetMeshes[tgtId] && ghost.physicsImpostor) {
          const asset = assetMeshes[tgtId];
          const dir = asset.position.subtract(ghost.position);
          if (dir.length() > 30) {
            ghost.physicsImpostor.applyForce(dir.normalize().scale(100), ghost.getAbsolutePosition());
            ghost.lookAt(asset.position, Math.PI / 2);
          }
        }
      });
    });

    // ── RAYCAST HOVER INTERACTIVITY ──
    scene.onPointerObservable.add((pointerInfo) => {
      if (pointerInfo.type === BABYLON.PointerEventTypes.POINTERMOVE) {
        const pickResult = scene.pick(scene.pointerX, scene.pointerY);
        if (pickResult.hit && pickResult.pickedMesh) {
          const mesh = pickResult.pickedMesh;
          if (mesh.metadata) {
            setHudData({
              id: mesh.metadata.id,
              type: mesh.metadata.type,
              role: mesh.metadata.role || "N/A",
              x: scene.pointerX + 15,
              y: scene.pointerY + 15
            });
            return;
          }
        }
        setHudData(null);
      }
    });

    // ── RENDER LOOP ──
    engine.runRenderLoop(() => {
      scene.render();
    });

    const handleResize = () => engine.resize();
    window.addEventListener("resize", handleResize);

    return () => {
      if (ws) ws.close();
      window.removeEventListener("resize", handleResize);
      scene.dispose();
      engine.dispose();
    };
  }, []);

  useEffect(() => {
    if (!sceneRef.current) return;
    const scene = sceneRef.current;
    const matN = scene.getMaterialByName("matNormal") as BABYLON.StandardMaterial;
    const matR = scene.getMaterialByName("matResolved") as BABYLON.StandardMaterial;
    
    // Triage mode toggles global materials
    const opacity = triageMode ? 0.05 : 1.0;
    if (matN) { matN.alpha = opacity; matN.transparent = triageMode; }
    if (matR) { matR.alpha = opacity; matR.transparent = triageMode; }

    // Active Filter toggles individual mesh visibility
    Object.values(meshesRef.current.users).forEach(ship => {
      let visible = true;
      if (activeFilter === "SERVICE_ACCOUNT") visible = ship.metadata.type === "service_account";
      else if (activeFilter === "EDGE_DEVICE") visible = ship.metadata.type === "edge_device";
      else if (activeFilter === "CONCEPT_DRIFT") visible = !!ship.metadata.driftAura;

      ship.visibility = visible ? 1.0 : (activeFilter === "ALL" ? 1.0 : 0.05);
      if (ship.metadata.trail) ship.metadata.trail.visibility = visible ? 1.0 : (activeFilter === "ALL" ? 1.0 : 0.05);
      
      const ghost = meshesRef.current.ghosts[ship.metadata.id];
      if (ghost) {
        ghost.visibility = visible ? 1.0 : (activeFilter === "ALL" ? 1.0 : 0.05);
        if (ghost.metadata.trail) ghost.metadata.trail.visibility = visible ? 1.0 : (activeFilter === "ALL" ? 1.0 : 0.05);
      }
    });

  }, [triageMode, activeFilter]);

  return (
    <>
      <canvas ref={canvasRef} className="w-full h-full outline-none" />
      
      {/* GLOBAL HUD */}
      <div className="absolute top-6 right-6 flex flex-col gap-3 z-40 pointer-events-none">
        <div className="bg-slate-900/60 backdrop-blur-md border border-slate-700/50 p-4 rounded text-white font-mono text-sm min-w-[250px]">
          <h3 className="text-blue-400 font-bold mb-2 tracking-wider">TACTICAL HUD</h3>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">System Integrity</span>
            <span className={globalStats.integrity < 50 ? "text-red-400" : "text-green-400"}>{globalStats.integrity.toFixed(1)}%</span>
          </div>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Active Connections</span>
            <span>{globalStats.connections}</span>
          </div>
          <div className="flex justify-between py-1 border-b border-slate-800">
            <span className="text-slate-400">Infrastructure Nodes</span>
            <span>{globalStats.activeAssets}</span>
          </div>
          <div className="flex flex-col gap-2 mt-2 border-t border-slate-700 pt-2">
            <div className="flex justify-between items-center">
              <span className="text-slate-300 font-bold">SOC Analyst Triage</span>
              <button 
                className={`px-3 py-1 rounded text-xs font-bold pointer-events-auto transition-colors ${triageMode ? "bg-red-900/60 text-red-400 border border-red-500/50" : "bg-slate-800 text-slate-400 border border-slate-600"}`}
                onClick={() => setTriageMode(!triageMode)}
              >
                {triageMode ? "BUDGET: TOP 1%" : "ALL TRAFFIC"}
              </button>
            </div>
            
            <div className="flex justify-between items-center mt-2">
              <span className="text-slate-300 font-bold">Focus Filter</span>
              <select 
                className="bg-slate-800 text-slate-300 text-xs font-bold p-1 rounded border border-slate-600 outline-none pointer-events-auto"
                value={activeFilter}
                onChange={(e) => setActiveFilter(e.target.value as any)}
              >
                <option value="ALL">None (Show All)</option>
                <option value="SERVICE_ACCOUNT">Service Accounts</option>
                <option value="EDGE_DEVICE">Edge Devices</option>
                <option value="CONCEPT_DRIFT">Concept Drift (Auras)</option>
              </select>
            </div>
          </div>
        </div>

        {blockedActors.length > 0 && (
          <div className="bg-slate-900/80 backdrop-blur-md border border-red-500/50 p-4 rounded text-white font-mono text-sm min-w-[250px] shadow-[0_0_15px_rgba(239,68,68,0.3)]">
            <h3 className="text-red-400 font-bold mb-2 tracking-wider flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse"></span>
              ACTIVE BAD ACTORS
            </h3>
            <div className="flex flex-col gap-1 max-h-[200px] overflow-y-auto">
              {blockedActors.map(actor => (
                <div key={actor} className="text-[10px] text-red-300 bg-red-500/10 px-2 py-1 rounded border border-red-500/20">
                  {actor}
                </div>
              ))}
            </div>
          </div>
        )}
        
        {/* LEGEND */}
        <div className="bg-slate-900/60 backdrop-blur-md border border-slate-700/50 p-4 rounded text-white font-mono text-xs">
          <div className="flex items-center gap-2 mb-1"><div className="w-3 h-3 bg-green-500 rounded-full"></div> Baseline Traffic</div>
          <div className="flex items-center gap-2 mb-1"><div className="w-3 h-3 bg-yellow-500 rounded-full"></div> Elevated Risk</div>
          <div className="flex items-center gap-2 mb-1"><div className="w-3 h-3 bg-red-500 rounded-full shadow-[0_0_8px_rgba(255,0,0,0.8)]"></div> Active Attack / Laser Fire</div>
          <div className="flex items-center gap-2 mt-3 pt-2 border-t border-slate-800"><div className="w-3 h-3 bg-gray-500 rounded-full opacity-50"></div> Ghost Ship (Predicted Path)</div>
        </div>
      </div>

      {/* HOVER TOOLTIP */}
      {hudData && (
        <div 
          className="absolute z-50 pointer-events-none bg-slate-900/80 backdrop-blur border border-slate-700 text-white font-mono text-xs p-3 rounded shadow-lg"
          style={{ top: hudData.y, left: hudData.x }}
        >
          <div className="font-bold text-blue-400 mb-1">{hudData.id}</div>
          <div className="text-slate-400">Type: <span className="text-slate-200 uppercase">{hudData.type}</span></div>
          {hudData.role !== "N/A" && <div className="text-slate-400">Cluster: <span className="text-slate-200">{hudData.role}</span></div>}
        </div>
      )}
    </>
  );
}
