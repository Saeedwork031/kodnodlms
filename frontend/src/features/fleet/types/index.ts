export interface Vehicle {
  name: string;
  vehicle: string;
  make: string;
  model: string;
  last_odometer: number;
  capacity: number;
  enabled: number;
  revision: number;
  registration_expires: string;
  permit_expires: string;
  insurance_expires: string;
  insurance_start: string;
  expires_in_days: number;
  driver: string | null;
  driver_name: string | null;
  off_road: boolean;
}
export interface FleetWorkspace {
  roles: string[];
  user: string;
  date: string;
  vehicles: Vehicle[];
  employees: { employee: string; employee_name: string }[];
}
export interface FleetHistory {
  name: string;
  from_date: string;
  to_date: string;
  state: string;
  revision: number;
  reason: string;
  employee?: string;
}
export interface FleetDetail {
  vehicle: string;
  roles: string[];
  user: string;
  driver_history: FleetHistory[];
  outages: FleetHistory[];
  corrections: {
    name: string;
    old_reading: number;
    new_reading: number;
    reason: string;
    state: string;
    revision: number;
    requested_by: string;
    approved_by: string | null;
  }[];
  logs: {
    name: string;
    date: string;
    employee: string;
    odometer: number;
    last_odometer: number;
    fuel_qty: number;
    price: number;
    invoice: string;
    fuel_cost: string | null;
    service_cost: string | null;
  }[];
  distance: number | null;
  distance_note: string;
  cost_per_km: string | null;
  fuel_cost: string;
  service_cost: string;
  recorded_cost: string;
  cost_note: string;
}
export type FleetMode = 'new' | 'driver' | 'log' | 'outage' | 'correction' | 'update';
