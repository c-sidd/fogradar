export type VehicleType = 'car' | 'motorcycle' | 'truck' | 'bus' | 'other';
export type Radius = 500 | 1000;
export type Environment = 'live' | 'simulation';
export interface Setup {
  baseUrl: string;
  vehicleType: VehicleType;
  radius: Radius;
  environment: Environment;
}
export interface Credentials {
  session_id: string;
  token: string;
  expires_at: number;
  websocket_path: string;
}
export interface Fix {
  timestamp: number;
  latitude: number;
  longitude: number;
  accuracy: number | null;
  speed: number | null;
  heading: number | null;
}
export interface Hazard {
  kind: 'stationary_vehicle' | 'sudden_braking' | 'potential_collision';
  severity: 'caution' | 'potential_hazard';
  distance_m: number;
  closing_speed_mps?: number | null;
  estimated_ttc_s?: number | null;
  time_to_closest_approach_s?: number | null;
  closest_approach_m?: number | null;
  deceleration_mps2?: number | null;
}
export interface Peer {
  id: string;
  distance_m: number;
  bearing_deg: number;
  relative_bearing_deg: number | null;
  speed_mps: number;
  heading_deg: number | null;
  vehicle_type: VehicleType;
  accuracy_m: number;
  age_ms: number;
  stale: boolean;
  uncertain: boolean;
  risk_level: 'unknown' | 'unassessed' | 'caution' | 'potential_hazard';
  hazards: Hazard[];
}
export interface Snapshot {
  type: 'vehicles.snapshot';
  timestamp: number;
  observer_sequence?: number;
  radius_m: Radius;
  environment: Environment;
  connected_vehicle_count: number;
  vehicles: Peer[];
  awareness_status:
    'awaiting_location' | 'available' | 'stale_location' | 'poor_gps';
}
export interface Telemetry {
  type: 'telemetry.update';
  session_id: string;
  sequence: number;
  timestamp: string;
  position: { latitude: number; longitude: number; accuracy_m: number };
  motion: { speed_mps: number; heading_deg: number | null };
}
