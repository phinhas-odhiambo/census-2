export interface TrendPoint { day: string; value: number }
export interface OverviewStats { total_households:number; total_members:number; completed_households:number; draft_households:number; submissions_today:number; submissions_over_time:TrendPoint[]; active_users_24h:number; synchronization:{synced_households:number;pending_households:number}; unsupported:string[] }
export interface PopulationBySex {sex:string|null;count:number}
export interface PopulationByAge {group:string;count:number}
export interface HouseholdSize {size:number;count:number}
export interface PopulationStats {total_population:number;population_by_sex:PopulationBySex[];population_by_age_group:PopulationByAge[];household_size_distribution:HouseholdSize[];average_household_size:number}
export interface QualityStats {total_records:number;incomplete_households:number;missing_gps:number;poor_gps_accuracy:number;incomplete_members:number;potential_duplicates:string}
export interface ActivityStats {registered_users:number;active_users_24h:number;users_with_submissions:number}
export interface SyncStats {synced_households:number;pending_households:number;last_synchronization:string|null;sync_queue:string}
export interface GeoFeature {type:"Feature";geometry:{type:string;coordinates:number[]}|null;properties:{household_id:string;household_code:string;submission_status:string;latitude:number;longitude:number;gps_accuracy_m:number;captured_at:string}}
export interface GeoJSONResponse {type:"FeatureCollection";features:GeoFeature[];meta:{returned:number;limit:number;hierarchy_supported:boolean}}
export interface Paginated<T> {count:number;next:string|null;previous:string|null;results:T[]}
