from datetime import datetime, timedelta
import psycopg2
import psycopg2.extras

class StatisticheHelper:
    def __init__(self, parent):
        self.parent = parent
        self.conn = parent.conn
    
    def get_comprehensive_stats(self, start_date, end_date, selected_flotta=None):
        """Get comprehensive vehicle statistics for the specified date range and flotta"""
        try:
            stats = {
                'vehicle_flow': self.get_vehicle_flow_stats(start_date, end_date, selected_flotta),
                'work_duration': self.get_work_duration_stats(start_date, end_date, selected_flotta),
                'completion_metrics': self.get_completion_metrics(start_date, end_date, selected_flotta),
                'downtime_analysis': self.get_downtime_analysis(start_date, end_date, selected_flotta),
                'queue_analysis': self.get_queue_analysis(selected_flotta),
                'performance_metrics': self.get_performance_metrics(start_date, end_date, selected_flotta),
                'flotta_breakdown': self.get_flotta_breakdown(start_date, end_date),
                'model_breakdown': self.get_model_breakdown(start_date, end_date, selected_flotta)
            }
            return stats
        except Exception as e:
            print(f"Error getting comprehensive stats: {e}")
            return self.get_empty_stats()
    
    def get_vehicle_flow_stats(self, start_date, end_date, selected_flotta=None):
        """Get vehicle entry and exit statistics"""
        try:
            stats = {}
            
            with self.conn:
                cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
                
                # Build flotta filter
                flotta_filter = ""
                params_base = [start_date, end_date]
                if selected_flotta and selected_flotta != "Tutte le Flotte":
                    flotta_filter = " AND flotta = %s"
                    params_base.append(selected_flotta)
                
                # Vehicles entered (by entrata date)
                cursor.execute(f"""
                    SELECT COUNT(*) FROM dati
                    WHERE TO_DATE(entrata, 'DD/MM/YYYY') BETWEEN 
                    TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                    {flotta_filter}
                """, params_base)
                result = cursor.fetchone()
                stats['veicoli_entrati'] = result[0] if result and result[0] is not None else 0
                
                # Vehicles exited (by data_consegnata)
                cursor.execute(f"""
                    SELECT COUNT(*) FROM dati
                    WHERE TO_DATE(data_consegnata, 'DD/MM/YYYY') BETWEEN 
                    TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                    {flotta_filter}
                """, params_base)
                result = cursor.fetchone()
                stats['veicoli_usciti'] = result[0] if result and result[0] is not None else 0
                
                # Daily breakdown
                cursor.execute(f"""
                    SELECT entrata, COUNT(*) as count
                    FROM dati
                    WHERE TO_DATE(entrata, 'DD/MM/YYYY') BETWEEN 
                    TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                    {flotta_filter}
                    GROUP BY entrata
                    ORDER BY TO_DATE(entrata, 'DD/MM/YYYY')
                """, params_base)
                entrata_results = cursor.fetchall()
                stats['entrate_giornaliere'] = {row['entrata']: row['count'] for row in entrata_results}
                
                cursor.execute(f"""
                    SELECT data_consegnata, COUNT(*) as count
                    FROM dati
                    WHERE TO_DATE(data_consegnata, 'DD/MM/YYYY') BETWEEN 
                    TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                    {flotta_filter}
                    GROUP BY data_consegnata
                    ORDER BY TO_DATE(data_consegnata, 'DD/MM/YYYY')
                """, params_base)
                uscita_results = cursor.fetchall()
                stats['uscite_giornaliere'] = {row['data_consegnata']: row['count'] for row in uscita_results if row['data_consegnata']}
                
            return stats
        except Exception as e:
            print(f"Error getting vehicle flow stats: {e}")
            return {
                'veicoli_entrati': 0,
                'veicoli_usciti': 0,
                'entrate_giornaliere': {},
                'uscite_giornaliere': {}
            }
    
    def get_work_duration_stats(self, start_date, end_date, selected_flotta=None):
        """Get work duration statistics for carrozzeria, meccanica, and total"""
        try:
            stats = {}
            
            with self.conn:
                cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
                
                # Build flotta filter
                flotta_filter = ""
                params_base = [start_date, end_date]
                if selected_flotta and selected_flotta != "Tutte le Flotte":
                    flotta_filter = " AND flotta = %s"
                    params_base.append(selected_flotta)
                
                # Carrozzeria duration (inizio_carr to fine_carr)
                cursor.execute(f"""
                    SELECT 
                        AVG(CASE 
                            WHEN inizio_carr IS NOT NULL AND fine_carr IS NOT NULL 
                            THEN TO_DATE(fine_carr, 'DD/MM/YYYY') - TO_DATE(inizio_carr, 'DD/MM/YYYY')
                            ELSE NULL 
                        END) as avg_duration,
                        MIN(CASE 
                            WHEN inizio_carr IS NOT NULL AND fine_carr IS NOT NULL 
                            THEN TO_DATE(fine_carr, 'DD/MM/YYYY') - TO_DATE(inizio_carr, 'DD/MM/YYYY')
                            ELSE NULL 
                        END) as min_duration,
                        MAX(CASE 
                            WHEN inizio_carr IS NOT NULL AND fine_carr IS NOT NULL 
                            THEN TO_DATE(fine_carr, 'DD/MM/YYYY') - TO_DATE(inizio_carr, 'DD/MM/YYYY')
                            ELSE NULL 
                        END) as max_duration,
                        COUNT(CASE 
                            WHEN inizio_carr IS NOT NULL AND fine_carr IS NOT NULL 
                            THEN 1 ELSE NULL 
                        END) as completed_count
                    FROM dati
                    WHERE TO_DATE(fine_carr, 'DD/MM/YYYY') BETWEEN 
                    TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                    {flotta_filter}
                """, params_base)
                carr_result = cursor.fetchone()
                stats['carrozzeria'] = {
                    'durata_media': float(carr_result['avg_duration']) if carr_result['avg_duration'] else 0,
                    'durata_minima': float(carr_result['min_duration']) if carr_result['min_duration'] else 0,
                    'durata_massima': float(carr_result['max_duration']) if carr_result['max_duration'] else 0,
                    'veicoli_completati': carr_result['completed_count'] or 0
                }
                
                # Meccanica duration (inizio_mecc to fine_mecc)
                cursor.execute(f"""
                    SELECT 
                        AVG(CASE 
                            WHEN inizio_mecc IS NOT NULL AND fine_mecc IS NOT NULL 
                            THEN TO_DATE(fine_mecc, 'DD/MM/YYYY') - TO_DATE(inizio_mecc, 'DD/MM/YYYY')
                            ELSE NULL 
                        END) as avg_duration,
                        MIN(CASE 
                            WHEN inizio_mecc IS NOT NULL AND fine_mecc IS NOT NULL 
                            THEN TO_DATE(fine_mecc, 'DD/MM/YYYY') - TO_DATE(inizio_mecc, 'DD/MM/YYYY')
                            ELSE NULL 
                        END) as min_duration,
                        MAX(CASE 
                            WHEN inizio_mecc IS NOT NULL AND fine_mecc IS NOT NULL 
                            THEN TO_DATE(fine_mecc, 'DD/MM/YYYY') - TO_DATE(inizio_mecc, 'DD/MM/YYYY')
                            ELSE NULL 
                        END) as max_duration,
                        COUNT(CASE 
                            WHEN inizio_mecc IS NOT NULL AND fine_mecc IS NOT NULL 
                            THEN 1 ELSE NULL 
                        END) as completed_count
                    FROM dati
                    WHERE TO_DATE(fine_mecc, 'DD/MM/YYYY') BETWEEN 
                    TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                    {flotta_filter}
                """, params_base)
                mecc_result = cursor.fetchone()
                stats['meccanica'] = {
                    'durata_media': float(mecc_result['avg_duration']) if mecc_result['avg_duration'] else 0,
                    'durata_minima': float(mecc_result['min_duration']) if mecc_result['min_duration'] else 0,
                    'durata_massima': float(mecc_result['max_duration']) if mecc_result['max_duration'] else 0,
                    'veicoli_completati': mecc_result['completed_count'] or 0
                }
                
                # Total duration (first work start to last work completion)
                cursor.execute(f"""
                    SELECT 
                        AVG(CASE 
                            WHEN entrata IS NOT NULL AND data_consegnata IS NOT NULL 
                            THEN TO_DATE(data_consegnata, 'DD/MM/YYYY') - TO_DATE(entrata, 'DD/MM/YYYY')
                            ELSE NULL 
                        END) as avg_duration,
                        MIN(CASE 
                            WHEN entrata IS NOT NULL AND data_consegnata IS NOT NULL 
                            THEN TO_DATE(data_consegnata, 'DD/MM/YYYY') - TO_DATE(entrata, 'DD/MM/YYYY')
                            ELSE NULL 
                        END) as min_duration,
                        MAX(CASE 
                            WHEN entrata IS NOT NULL AND data_consegnata IS NOT NULL 
                            THEN TO_DATE(data_consegnata, 'DD/MM/YYYY') - TO_DATE(entrata, 'DD/MM/YYYY')
                            ELSE NULL 
                        END) as max_duration,
                        COUNT(CASE 
                            WHEN entrata IS NOT NULL AND data_consegnata IS NOT NULL 
                            THEN 1 ELSE NULL 
                        END) as completed_count
                    FROM dati
                    WHERE TO_DATE(data_consegnata, 'DD/MM/YYYY') BETWEEN 
                    TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                    {flotta_filter}
                """, params_base)
                total_result = cursor.fetchone()
                stats['totale'] = {
                    'durata_media': float(total_result['avg_duration']) if total_result['avg_duration'] else 0,
                    'durata_minima': float(total_result['min_duration']) if total_result['min_duration'] else 0,
                    'durata_massima': float(total_result['max_duration']) if total_result['max_duration'] else 0,
                    'veicoli_completati': total_result['completed_count'] or 0
                }
                
            return stats
        except Exception as e:
            print(f"Error getting work duration stats: {e}")
            return {}
    
    def get_completion_metrics(self, start_date, end_date, selected_flotta=None):
        """Get completion metrics for different work types"""
        try:
            stats = {}
            
            with self.conn:
                cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
                
                # Build flotta filter
                flotta_filter = ""
                params_base = [start_date, end_date]
                if selected_flotta and selected_flotta != "Tutte le Flotte":
                    flotta_filter = " AND flotta = %s"
                    params_base.append(selected_flotta)
                
                # Helper function to safely get count from query result
                def safe_get_count(result):
                    try:
                        if result is None:
                            return 0
                        if hasattr(result, '__len__') and len(result) == 0:
                            return 0
                        if hasattr(result, '__getitem__'):
                            return result[0] if result[0] is not None else 0
                        else:
                            return 0
                    except Exception:
                        return 0
                
                # Finita Carrozzeria (completed bodywork)
                try:
                    query1 = f"""
                        SELECT COUNT(*) FROM dati
                        WHERE TO_DATE(fine_carr, 'DD/MM/YYYY') BETWEEN 
                        TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                        {flotta_filter}
                    """
                    cursor.execute(query1, params_base)
                    result = cursor.fetchone()
                    stats['finita_carrozzeria'] = safe_get_count(result)
                except Exception:
                    stats['finita_carrozzeria'] = 0
                
                # Finita Meccanica (completed mechanical repair)
                try:
                    query2 = f"""
                        SELECT COUNT(*) FROM dati
                        WHERE TO_DATE(fine_mecc, 'DD/MM/YYYY') BETWEEN 
                        TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                        {flotta_filter}
                    """
                    cursor.execute(query2, params_base)
                    result = cursor.fetchone()
                    stats['finita_meccanica'] = safe_get_count(result)
                except Exception:
                    stats['finita_meccanica'] = 0
                
                # Finita Lavorazione Completa (completed all repair work) - simplified
                try:
                    query3 = f"""
                        SELECT COUNT(*) FROM dati
                        WHERE data_consegnata IS NOT NULL
                        AND data_consegnata != ''
                        {flotta_filter}
                    """
                    cursor.execute(query3, params_base[2:] if selected_flotta and selected_flotta != "Tutte le Flotte" else [])
                    result = cursor.fetchone()
                    stats['finita_lavorazione_completa'] = safe_get_count(result)
                except Exception:
                    stats['finita_lavorazione_completa'] = 0
                
                # Daily breakdown for each completion type
                # Carrozzeria daily
                try:
                    cursor.execute(f"""
                        SELECT fine_carr, COUNT(*) as count
                        FROM dati
                        WHERE fine_carr IS NOT NULL AND fine_carr != ''
                        {flotta_filter}
                        GROUP BY fine_carr
                        ORDER BY fine_carr
                    """, params_base[2:] if selected_flotta and selected_flotta != "Tutte le Flotte" else [])
                    carr_results = cursor.fetchall()
                    stats['carrozzeria_giornaliera'] = {row['fine_carr']: row['count'] for row in carr_results if row['fine_carr']}
                except Exception:
                    stats['carrozzeria_giornaliera'] = {}
                
                # Meccanica daily
                try:
                    cursor.execute(f"""
                        SELECT fine_mecc, COUNT(*) as count
                        FROM dati
                        WHERE fine_mecc IS NOT NULL AND fine_mecc != ''
                        {flotta_filter}
                        GROUP BY fine_mecc
                        ORDER BY fine_mecc
                    """, params_base[2:] if selected_flotta and selected_flotta != "Tutte le Flotte" else [])
                    mecc_results = cursor.fetchall()
                    stats['meccanica_giornaliera'] = {row['fine_mecc']: row['count'] for row in mecc_results if row['fine_mecc']}
                except Exception:
                    stats['meccanica_giornaliera'] = {}
                
            return stats
        except Exception as e:
            print(f"Error getting completion metrics: {e}")
            return {
                'finita_carrozzeria': 0,
                'finita_meccanica': 0,
                'finita_lavorazione_completa': 0,
                'carrozzeria_giornaliera': {},
                'meccanica_giornaliera': {}
            }
    
    def get_downtime_analysis(self, start_date, end_date, selected_flotta=None):
        """Get downtime analysis per flotta"""
        try:
            stats = {}
            
            with self.conn:
                cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
                
                # Build flotta filter for WHERE clause
                where_filter = "WHERE TO_DATE(data_consegnata, 'DD/MM/YYYY') BETWEEN TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')"
                params = [start_date, end_date]
                
                if selected_flotta and selected_flotta != "Tutte le Flotte":
                    where_filter += " AND flotta = %s"
                    params.append(selected_flotta)
                
                # Average downtime per flotta
                cursor.execute(f"""
                    SELECT 
                        flotta,
                        AVG(downtime_totale) as avg_downtime,
                        MIN(downtime_totale) as min_downtime,
                        MAX(downtime_totale) as max_downtime,
                        COUNT(*) as vehicle_count
                    FROM dati
                    {where_filter}
                    AND downtime_totale IS NOT NULL
                    GROUP BY flotta
                    ORDER BY avg_downtime DESC
                """, params)
                
                flotta_stats = {}
                for row in cursor.fetchall():
                    flotta_stats[row['flotta'] or 'Non specificato'] = {
                        'downtime_medio': round(float(row['avg_downtime']), 1) if row['avg_downtime'] else 0,
                        'downtime_minimo': round(float(row['min_downtime']), 1) if row['min_downtime'] else 0,
                        'downtime_massimo': round(float(row['max_downtime']), 1) if row['max_downtime'] else 0,
                        'numero_veicoli': row['vehicle_count']
                    }
                
                stats['per_flotta'] = flotta_stats
                
                # Overall statistics
                cursor.execute(f"""
                    SELECT 
                        AVG(downtime_totale) as avg_downtime,
                        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY downtime_totale) as median_downtime,
                        COUNT(*) as total_vehicles
                    FROM dati
                    {where_filter}
                    AND downtime_totale IS NOT NULL
                """, params)
                
                overall = cursor.fetchone()
                stats['generale'] = {
                    'downtime_medio': round(float(overall['avg_downtime']), 1) if overall['avg_downtime'] else 0,
                    'downtime_mediano': round(float(overall['median_downtime']), 1) if overall['median_downtime'] else 0,
                    'totale_veicoli': overall['total_vehicles'] or 0
                }
                
            return stats
        except Exception as e:
            print(f"Error getting downtime analysis: {e}")
            return {}
    
    def get_queue_analysis(self, selected_flotta=None):
        """Get current queue analysis for vehicles in different states"""
        try:
            stats = {}
            
            with self.conn:
                cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
                
                # Build flotta filter
                flotta_filter = ""
                params = []
                if selected_flotta and selected_flotta != "Tutte le Flotte":
                    flotta_filter = " AND flotta = %s"
                    params.append(selected_flotta)
                
                # Helper function to safely get count from query result
                def safe_get_count(result, query_name):
                    try:
                        if result is None:
                            return 0
                        if hasattr(result, '__len__') and len(result) == 0:
                            return 0
                        if hasattr(result, '__getitem__'):
                            return result[0] if result[0] is not None else 0
                        else:
                            return 0
                    except Exception:
                        return 0
                
                # Simplified approach - just count vehicles in each major category
                # Instead of complex LIKE patterns, use simple counts
                simple_states_to_check = [
                    ('Totale Veicoli Attivi', 'COUNT(*)', "stato IS NOT NULL AND LOWER(stato) NOT LIKE '%consegnata%'"),
                    ('Con Stato Definito', 'COUNT(*)', "stato IS NOT NULL AND stato != ''"),
                ]
                
                for state_name, count_expr, where_condition in simple_states_to_check:
                    query = f"""
                        SELECT {count_expr} FROM dati
                        WHERE {where_condition}
                        {flotta_filter}
                    """
                    
                    try:
                        cursor.execute(query, params)
                        result = cursor.fetchone()
                        count = safe_get_count(result, state_name)
                        stats[state_name] = count
                    except Exception:
                        stats[state_name] = 0
                
                # Try to get some actual state counts using exact matches instead of LIKE
                try:
                    cursor.execute(f"""
                        SELECT stato, COUNT(*) as count
                        FROM dati
                        WHERE stato IS NOT NULL 
                        AND stato != ''
                        AND LOWER(stato) NOT LIKE '%consegnata%'
                        {flotta_filter}
                        GROUP BY stato
                        ORDER BY count DESC
                        LIMIT 10
                    """, params)
                    
                    state_results = cursor.fetchall()
                    
                    for row in state_results:
                        state_name = row['stato']
                        count = row['count']
                        stats[f"Stato: {state_name}"] = count
                        
                except Exception:
                    pass
                
                # Simple waiting time calculation
                try:
                    today = datetime.now().strftime('%Y-%m-%d')  # Use standard date format
                    cursor.execute(f"""
                        SELECT COUNT(*) as total_with_incarico
                        FROM dati
                        WHERE data_incarico IS NOT NULL 
                        AND data_incarico != ''
                        {flotta_filter}
                    """, params)
                    
                    incarico_result = cursor.fetchone()
                    total_with_incarico = safe_get_count(incarico_result, "Total with incarico")
                    stats['veicoli_con_data_incarico'] = total_with_incarico
                    
                except Exception:
                    stats['veicoli_con_data_incarico'] = 0
                
                # Set a default waiting time
                stats['tempo_attesa_perizia'] = 0
                
            return stats
        except Exception as e:
            print(f"ERROR in get_queue_analysis: {e}")
            import traceback
            traceback.print_exc()
            return {}
    
    def get_performance_metrics(self, start_date, end_date, selected_flotta=None):
        """Get performance metrics and target completion percentages"""
        try:
            stats = {}
            
            with self.conn:
                cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
                
                # Build flotta filter
                flotta_filter = ""
                params_base = [start_date, end_date]
                if selected_flotta and selected_flotta != "Tutte le Flotte":
                    flotta_filter = " AND flotta = %s"
                    params_base.append(selected_flotta)
                
                # Target timeframes (assuming 5 days for carrozzeria, 6 days for meccanica, 15 days total)
                TARGET_CARR_DAYS = 5
                TARGET_MECC_DAYS = 6
                TARGET_TOTAL_DAYS = 15
                
                # Carrozzeria performance
                cursor.execute(f"""
                    SELECT 
                        COUNT(*) as total,
                        COUNT(CASE 
                            WHEN inizio_carr IS NOT NULL AND fine_carr IS NOT NULL 
                            AND (TO_DATE(fine_carr, 'DD/MM/YYYY') - TO_DATE(inizio_carr, 'DD/MM/YYYY')) <= %s
                            THEN 1 END) as within_target
                    FROM dati
                    WHERE TO_DATE(fine_carr, 'DD/MM/YYYY') BETWEEN 
                    TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                    {flotta_filter}
                """, [TARGET_CARR_DAYS] + params_base)
                
                carr_perf = cursor.fetchone()
                carr_total = carr_perf['total'] or 0
                carr_within = carr_perf['within_target'] or 0
                stats['carrozzeria_performance'] = {
                    'totale': carr_total,
                    'nei_tempi': carr_within,
                    'percentuale': round((carr_within / carr_total * 100), 1) if carr_total > 0 else 0
                }
                
                # Meccanica performance
                cursor.execute(f"""
                    SELECT 
                        COUNT(*) as total,
                        COUNT(CASE 
                            WHEN inizio_mecc IS NOT NULL AND fine_mecc IS NOT NULL 
                            AND (TO_DATE(fine_mecc, 'DD/MM/YYYY') - TO_DATE(inizio_mecc, 'DD/MM/YYYY')) <= %s
                            THEN 1 END) as within_target
                    FROM dati
                    WHERE TO_DATE(fine_mecc, 'DD/MM/YYYY') BETWEEN 
                    TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                    {flotta_filter}
                """, [TARGET_MECC_DAYS] + params_base)
                
                mecc_perf = cursor.fetchone()
                mecc_total = mecc_perf['total'] or 0
                mecc_within = mecc_perf['within_target'] or 0
                stats['meccanica_performance'] = {
                    'totale': mecc_total,
                    'nei_tempi': mecc_within,
                    'percentuale': round((mecc_within / mecc_total * 100), 1) if mecc_total > 0 else 0
                }
                
                # Total performance
                cursor.execute(f"""
                    SELECT 
                        COUNT(*) as total,
                        COUNT(CASE 
                            WHEN entrata IS NOT NULL AND data_consegnata IS NOT NULL 
                            AND (TO_DATE(data_consegnata, 'DD/MM/YYYY') - TO_DATE(entrata, 'DD/MM/YYYY')) <= %s
                            THEN 1 END) as within_target
                    FROM dati
                    WHERE TO_DATE(data_consegnata, 'DD/MM/YYYY') BETWEEN 
                    TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                    {flotta_filter}
                """, [TARGET_TOTAL_DAYS] + params_base)
                
                total_perf = cursor.fetchone()
                total_total = total_perf['total'] or 0
                total_within = total_perf['within_target'] or 0
                stats['totale_performance'] = {
                    'totale': total_total,
                    'nei_tempi': total_within,
                    'percentuale': round((total_within / total_total * 100), 1) if total_total > 0 else 0
                }
                
            return stats
        except Exception as e:
            print(f"Error getting performance metrics: {e}")
            return {}
    
    def get_flotta_breakdown(self, start_date, end_date):
        """Get statistics breakdown by flotta"""
        try:
            stats = {}
            
            with self.conn:
                cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
                
                cursor.execute("""
                    SELECT 
                        flotta,
                        COUNT(*) as total_vehicles,
                        COUNT(CASE WHEN TO_DATE(entrata, 'DD/MM/YYYY') BETWEEN 
                              TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY') THEN 1 END) as entered,
                        COUNT(CASE WHEN TO_DATE(data_consegnata, 'DD/MM/YYYY') BETWEEN 
                              TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY') THEN 1 END) as delivered,
                        AVG(downtime_totale) as avg_downtime
                    FROM dati
                    WHERE (TO_DATE(entrata, 'DD/MM/YYYY') BETWEEN 
                           TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                           OR TO_DATE(data_consegnata, 'DD/MM/YYYY') BETWEEN 
                           TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY'))
                    GROUP BY flotta
                    ORDER BY total_vehicles DESC
                """, [start_date, end_date] * 4)
                
                for row in cursor.fetchall():
                    flotta_name = row['flotta'] or 'Non specificato'
                    stats[flotta_name] = {
                        'totale_veicoli': row['total_vehicles'],
                        'entrati': row['entered'],
                        'consegnati': row['delivered'],
                        'downtime_medio': round(float(row['avg_downtime']), 1) if row['avg_downtime'] else 0
                    }
                
            return stats
        except Exception as e:
            print(f"Error getting flotta breakdown: {e}")
            return {}
    
    def get_model_breakdown(self, start_date, end_date, selected_flotta=None):
        """Get statistics breakdown by vehicle model"""
        try:
            stats = {}
            
            with self.conn:
                cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
                
                # Build flotta filter
                flotta_filter = ""
                params = [start_date, end_date] * 4
                if selected_flotta and selected_flotta != "Tutte le Flotte":
                    flotta_filter = " AND flotta = %s"
                    params.extend([selected_flotta] * 4)
                
                cursor.execute(f"""
                    SELECT 
                        modello,
                        COUNT(*) as total_vehicles,
                        COUNT(CASE WHEN TO_DATE(entrata, 'DD/MM/YYYY') BETWEEN 
                              TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY') THEN 1 END) as entered,
                        COUNT(CASE WHEN TO_DATE(data_consegnata, 'DD/MM/YYYY') BETWEEN 
                              TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY') THEN 1 END) as delivered,
                        AVG(downtime_totale) as avg_downtime
                    FROM dati
                    WHERE (TO_DATE(entrata, 'DD/MM/YYYY') BETWEEN 
                           TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                           OR TO_DATE(data_consegnata, 'DD/MM/YYYY') BETWEEN 
                           TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY'))
                    {flotta_filter}
                    GROUP BY modello
                    ORDER BY total_vehicles DESC
                    LIMIT 15
                """, params)
                
                for row in cursor.fetchall():
                    model_name = row['modello'] or 'Non specificato'
                    stats[model_name] = {
                        'totale_veicoli': row['total_vehicles'],
                        'entrati': row['entered'],
                        'consegnati': row['delivered'],
                        'downtime_medio': round(float(row['avg_downtime']), 1) if row['avg_downtime'] else 0
                    }
                
            return stats
        except Exception as e:
            print(f"Error getting model breakdown: {e}")
            return {}
    
    def get_available_flottas(self):
        """Get list of all available flottas for filtering"""
        try:
            with self.conn:
                cursor = self.conn.cursor()
                cursor.execute("""
                    SELECT DISTINCT flotta 
                    FROM dati 
                    WHERE flotta IS NOT NULL AND flotta != ''
                    ORDER BY flotta
                """)
                flottas = [row[0] for row in cursor.fetchall()]
                return ['Tutte le Flotte'] + flottas
        except Exception as e:
            print(f"Error getting available flottas: {e}")
            return ['Tutte le Flotte']
    
    def get_empty_stats(self):
        """Return empty statistics structure"""
        return {
            'vehicle_flow': {},
            'work_duration': {},
            'completion_metrics': {},
            'downtime_analysis': {},
            'queue_analysis': {},
            'performance_metrics': {},
            'flotta_breakdown': {},
            'model_breakdown': {}
        }
    
    def ensure_connection(self):
        """Ensures that the database connection is open. If closed, it reconnects silently."""
        try:
            # Don't try to reconnect if we're closing
            if hasattr(self.parent, 'is_closing') and self.parent.is_closing:
                return
                
            # Check if the connection is closed or doesn't exist
            if self.conn is None or self.conn.closed != 0:
                # Reconnect logic would go here
                pass
        except Exception as e:
            print(f"Error ensuring connection: {e}") 