export interface PhysicsReport {
  cognitive_entropy?: string;
  context_authorization?: string;
  digital_twin_deviation?: string;
  boundary_crossing?: string;
  environmental_context?: string;
  structural_anomaly?: string;
}

export interface ShapValues {
  v_gnn: number;
  v_coi: number;
  v_cog: number;
  v_twindev: number;
  v_ctx: number;
  v_env: number;
}

export interface Alert {
  id: number;
  timestamp: string;
  source_node_id: string;
  target_node_id: string;
  attack_type: string;
  gate_decision: "AUTO_BLOCK" | "ABSTAIN_ESCALATE" | "ALLOW";
  confidence: number;
  S1?: number;
  S2?: number;
  physics_report: PhysicsReport;
  shap_values: ShapValues;
  is_overridden: boolean;
  location_name?: string;
}
