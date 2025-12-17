"""
Database management module for the FIFA World Cup Database Query System.

Handles database reset, repopulation, and statistics.
"""

import os
import sys
from typing import List, Dict, Tuple, Any, Optional
from .config import CSV_DIRECTORY
from .db import DatabaseConnection


# Table names in dependency order (for proper deletion and insertion)
TABLES_IN_ORDER = [
    'CONFEDERATIONS',
    'PLAYER_POSITIONS', 
    'AWARDS',
    'TEAMS',
    'PLAYERS',
    'CITIES',
    'MANAGERS',
    'REFEREES',
    'STADIUMS',
    'TOURNAMENTS',
    'STAGE_HIERARCHY',
    'QUALIFIED_TEAMS',
    'SQUADS',
    'TOURNAMENT_STANDINGS',
    'AWARD_WINNERS',
    'MATCHES',
    'MANAGER_APPEARANCES',
    'PLAYER_APPEARANCES',
    'GOALS',
    'BOOKINGS',
    'SUBSTITUTIONS',
    'PENALTY_KICKS'
]

# Reverse order for deletion (to respect foreign key constraints)
TABLES_REVERSE = list(reversed(TABLES_IN_ORDER))


class DatabaseManager:
    """Handles database management operations."""
    
    def __init__(self, db: DatabaseConnection):
        self.db = db
    
    def get_database_stats(self) -> List[Tuple[str, int]]:
        """Get row counts for all tables."""
        stats = []
        for table in TABLES_IN_ORDER:
            try:
                count = self.db.get_table_row_count(table)
                stats.append((table, count))
            except Exception:
                stats.append((table, -1))  # -1 indicates error
        return stats
    
    def delete_all_data(self, progress_callback=None) -> Tuple[bool, str]:
        """
        Delete all data from all tables.
        
        Args:
            progress_callback: Optional function(message, current, total) for progress updates
            
        Returns:
            Tuple of (success, message)
        """
        total = len(TABLES_REVERSE)
        
        try:
            for i, table in enumerate(TABLES_REVERSE):
                if progress_callback:
                    progress_callback(f"Deleting from {table}...", i + 1, total)
                
                self.db.execute_non_query(f"DELETE FROM {table}")
            
            return True, "All data deleted successfully"
        except Exception as e:
            return False, f"Error deleting data: {e}"
    
    def repopulate_database(self, progress_callback=None) -> Tuple[bool, str, Dict[str, int]]:
        """
        Repopulate database from CSV files using populate_worldcup_db.py
        
        Args:
            progress_callback: Optional function(message) for progress updates
            
        Returns:
            Tuple of (success, message, row_counts)
        """
        if not os.path.exists(CSV_DIRECTORY):
            return False, f"CSV directory not found: {CSV_DIRECTORY}", {}
        
        row_counts = {}
        
        try:
            # Import the populate_database function from the standalone script
            # First, add the parent directory to sys.path if needed
            script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            if script_dir not in sys.path:
                sys.path.insert(0, script_dir)
            
            # Import functions from populate_worldcup_db
            from populate_worldcup_db import (
                read_csv, clean_value, to_int, to_bit,
                extract_confederations_from_csv, extract_confederations,
                extract_player_positions, extract_awards_from_csv, extract_awards_from_winners,
                extract_teams, extract_players, extract_cities, extract_managers,
                extract_referees, extract_stadiums, extract_tournaments,
                extract_qualified_teams, extract_squads, extract_tournament_standings,
                extract_award_winners, extract_matches, extract_manager_appearances,
                extract_player_appearances, extract_goals, extract_bookings,
                extract_substitutions, extract_penalty_kicks
            )
            
            # Override CSV_DIR for the imported functions
            import populate_worldcup_db
            original_csv_dir = populate_worldcup_db.CSV_DIR
            populate_worldcup_db.CSV_DIR = CSV_DIRECTORY
            
            if progress_callback:
                progress_callback("Reading CSV files...")
            
            # Read all CSV files
            teams_data = read_csv('teams.csv')
            players_data = read_csv('players.csv')
            managers_data = read_csv('managers.csv')
            referees_data = read_csv('referees.csv')
            stadiums_data = read_csv('stadiums.csv')
            tournaments_data = read_csv('tournaments.csv')
            qualified_data = read_csv('qualified_teams.csv')
            squads_data = read_csv('squads.csv')
            standings_data = read_csv('tournament_standings.csv')
            winners_data = read_csv('award_winners.csv')
            awards_data = read_csv('awards.csv')
            confederations_data = read_csv('confederations.csv')
            matches_data = read_csv('matches.csv')
            manager_appearances_data = read_csv('manager_appearances.csv')
            player_appearances_data = read_csv('player_appearances.csv')
            referee_appearances_data = read_csv('referee_appearances.csv')
            goals_data = read_csv('goals.csv')
            bookings_data = read_csv('bookings.csv')
            substitutions_data = read_csv('substitutions.csv')
            penalty_data = read_csv('penalty_kicks.csv')
            
            # 1. CONFEDERATIONS
            if progress_callback:
                progress_callback("Loading CONFEDERATIONS...")
            if confederations_data:
                records = extract_confederations_from_csv()
            else:
                records = extract_confederations(teams_data)
            if records:
                self.db.execute_many(
                    """INSERT INTO CONFEDERATIONS 
                       (confederation_id, confederation_name, confederation_code, confederation_wikipedia)
                       VALUES (%s, %s, %s, %s)""", records)
            row_counts['CONFEDERATIONS'] = len(records)
            
            # 2. PLAYER_POSITIONS
            if progress_callback:
                progress_callback("Loading PLAYER_POSITIONS...")
            records = extract_player_positions(player_appearances_data, squads_data)
            if records:
                self.db.execute_many(
                    "INSERT INTO PLAYER_POSITIONS (position_code, position_name) VALUES (%s, %s)", records)
            row_counts['PLAYER_POSITIONS'] = len(records)
            
            # 3. AWARDS
            if progress_callback:
                progress_callback("Loading AWARDS...")
            if awards_data:
                records = extract_awards_from_csv()
            else:
                records = extract_awards_from_winners(winners_data)
            if records:
                self.db.execute_many(
                    "INSERT INTO AWARDS (award_id, award_name, award_description, year_introduced) VALUES (%s, %s, %s, %s)", records)
            row_counts['AWARDS'] = len(records)
            
            # 4. TEAMS
            if progress_callback:
                progress_callback("Loading TEAMS...")
            records = extract_teams(teams_data)
            if records:
                self.db.execute_many(
                    """INSERT INTO TEAMS (team_id, team_name, team_code, mens_team, womens_team,
                       federation_name, region_name, mens_team_wikipedia_link, womens_team_wikipedia_link,
                       federation_wikipedia_link, confederation_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", records)
            row_counts['TEAMS'] = len(records)
            
            # 5. PLAYERS
            if progress_callback:
                progress_callback("Loading PLAYERS...")
            records = extract_players(players_data)
            if records:
                self.db.execute_many(
                    """INSERT INTO PLAYERS (player_id, family_name, given_name, birth_date, female,
                       goal_keeper, defender, midfielder, forward, player_wikipedia_link) 
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", records)
            row_counts['PLAYERS'] = len(records)
            
            # 6. CITIES
            if progress_callback:
                progress_callback("Loading CITIES...")
            records = extract_cities(stadiums_data, teams_data)
            city_mapping = {r[1]: r[0] for r in records}
            if records:
                self.db.execute_many(
                    "INSERT INTO CITIES (city_id, city_name, city_wikipedia_link, country_id) VALUES (%s,%s,%s,%s)", records)
            row_counts['CITIES'] = len(records)
            
            # 7. MANAGERS
            if progress_callback:
                progress_callback("Loading MANAGERS...")
            records = extract_managers(managers_data, teams_data)
            if records:
                self.db.execute_many(
                    """INSERT INTO MANAGERS (manager_id, family_name, given_name, female, country_id, manager_wikipedia_link)
                       VALUES (%s,%s,%s,%s,%s,%s)""", records)
            row_counts['MANAGERS'] = len(records)
            
            # 8. REFEREES
            if progress_callback:
                progress_callback("Loading REFEREES...")
            records = extract_referees(referees_data, teams_data, referee_appearances_data)
            if records:
                self.db.execute_many(
                    """INSERT INTO REFEREES (referee_id, family_name, given_name, female, country_id, confederation_id, referee_wikipedia_link)
                       VALUES (%s,%s,%s,%s,%s,%s,%s)""", records)
            row_counts['REFEREES'] = len(records)
            
            # 9. STADIUMS
            if progress_callback:
                progress_callback("Loading STADIUMS...")
            records = extract_stadiums(stadiums_data, city_mapping)
            if records:
                self.db.execute_many(
                    "INSERT INTO STADIUMS (stadium_id, stadium_name, city_id, stadium_capacity, stadium_wikipedia_link) VALUES (%s,%s,%s,%s,%s)", records)
            row_counts['STADIUMS'] = len(records)
            
            # 10. TOURNAMENTS
            if progress_callback:
                progress_callback("Loading TOURNAMENTS...")
            records = extract_tournaments(tournaments_data, teams_data)
            if records:
                self.db.execute_many(
                    """INSERT INTO TOURNAMENTS (tournament_id, tournament_name, start_date, end_date, year, host_won,
                       count_teams, group_stage, second_group_stage, final_round, round_of_16, quarter_finals,
                       semi_finals, third_place_match, final, host_team_id, winner_team_id)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", records)
            row_counts['TOURNAMENTS'] = len(records)
            
            # 11. STAGE_HIERARCHY (manual data, not from CSV)
            # Must be before QUALIFIED_TEAMS and MATCHES due to FK constraints
            if progress_callback:
                progress_callback("Loading STAGE_HIERARCHY...")
            stage_records = [
                ('group stage', 1),
                ('second group stage', 2),
                ('final round', 2),
                ('round of 16', 3),
                ('quarter-finals', 4),
                ('quarter-final', 4),
                ('semi-finals', 5),
                ('semi-final', 5),
                ('third-place match', 6),
                ('final', 7)
            ]
            self.db.execute_many(
                "INSERT INTO STAGE_HIERARCHY (stage_name, stage_level) VALUES (%s, %s)", stage_records)
            row_counts['STAGE_HIERARCHY'] = len(stage_records)
            
            # 12. QUALIFIED_TEAMS
            if progress_callback:
                progress_callback("Loading QUALIFIED_TEAMS...")
            records = extract_qualified_teams(qualified_data)
            if records:
                self.db.execute_many(
                    "INSERT INTO QUALIFIED_TEAMS (tournament_id, team_id, performance) VALUES (%s,%s,%s)", records)
            row_counts['QUALIFIED_TEAMS'] = len(records)
            
            # 13. SQUADS
            if progress_callback:
                progress_callback("Loading SQUADS...")
            records = extract_squads(squads_data)
            if records:
                self.db.execute_many(
                    "INSERT INTO SQUADS (tournament_id, team_id, player_id, shirt_number, position_code) VALUES (%s,%s,%s,%s,%s)", records)
            row_counts['SQUADS'] = len(records)
            
            # 14. TOURNAMENT_STANDINGS
            if progress_callback:
                progress_callback("Loading TOURNAMENT_STANDINGS...")
            records = extract_tournament_standings(standings_data)
            if records:
                self.db.execute_many(
                    "INSERT INTO TOURNAMENT_STANDINGS (tournament_id, team_id, position) VALUES (%s,%s,%s)", records)
            row_counts['TOURNAMENT_STANDINGS'] = len(records)
            
            # 15. AWARD_WINNERS
            if progress_callback:
                progress_callback("Loading AWARD_WINNERS...")
            records = extract_award_winners(winners_data)
            if records:
                self.db.execute_many(
                    "INSERT INTO AWARD_WINNERS (tournament_id, award_id, player_id, shared) VALUES (%s,%s,%s,%s)", records)
            row_counts['AWARD_WINNERS'] = len(records)
            
            # 16. MATCHES
            if progress_callback:
                progress_callback("Loading MATCHES...")
            records = extract_matches(matches_data, referee_appearances_data)
            if records:
                self.db.execute_many(
                    """INSERT INTO MATCHES (match_id, tournament_id, match_name, stage_name, group_name,
                       replayed, replay, match_date, match_time, stadium_id, home_team_id, away_team_id, referee_id,
                       home_team_score, away_team_score, extra_time, penalty_shootout, score_penalties,
                       home_team_score_penalties, away_team_score_penalties)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", records)
            row_counts['MATCHES'] = len(records)
            
            # 17. MANAGER_APPEARANCES
            if progress_callback:
                progress_callback("Loading MANAGER_APPEARANCES...")
            records = extract_manager_appearances(manager_appearances_data)
            if records:
                self.db.execute_many(
                    "INSERT INTO MANAGER_APPEARANCES (match_id, team_id, manager_id) VALUES (%s,%s,%s)", records)
            row_counts['MANAGER_APPEARANCES'] = len(records)
            
            # 18. PLAYER_APPEARANCES
            if progress_callback:
                progress_callback("Loading PLAYER_APPEARANCES...")
            records = extract_player_appearances(player_appearances_data)
            if records:
                self.db.execute_many(
                    "INSERT INTO PLAYER_APPEARANCES (match_id, player_id, starter, substitute, position_code) VALUES (%s,%s,%s,%s,%s)", records)
            row_counts['PLAYER_APPEARANCES'] = len(records)
            
            # 19. GOALS
            if progress_callback:
                progress_callback("Loading GOALS...")
            records = extract_goals(goals_data)
            if records:
                self.db.execute_many(
                    """INSERT INTO GOALS (goal_id, match_id, player_id, minute_regulation, minute_stoppage, match_period, own_goal, penalty)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""", records)
            row_counts['GOALS'] = len(records)
            
            # 20. BOOKINGS
            if progress_callback:
                progress_callback("Loading BOOKINGS...")
            records = extract_bookings(bookings_data)
            if records:
                self.db.execute_many(
                    """INSERT INTO BOOKINGS (booking_id, match_id, player_id, minute_regulation, minute_stoppage,
                       match_period, yellow_card, red_card, second_yellow_card, sending_off)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", records)
            row_counts['BOOKINGS'] = len(records)
            
            # 21. SUBSTITUTIONS
            if progress_callback:
                progress_callback("Loading SUBSTITUTIONS...")
            records = extract_substitutions(substitutions_data)
            if records:
                self.db.execute_many(
                    """INSERT INTO SUBSTITUTIONS (substitution_id, match_id, player_id, going_off, coming_on,
                       minute_regulation, minute_stoppage, match_period) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""", records)
            row_counts['SUBSTITUTIONS'] = len(records)
            
            # 22. PENALTY_KICKS
            if progress_callback:
                progress_callback("Loading PENALTY_KICKS...")
            records = extract_penalty_kicks(penalty_data)
            if records:
                self.db.execute_many(
                    "INSERT INTO PENALTY_KICKS (penalty_kick_id, match_id, player_id, converted) VALUES (%s,%s,%s,%s)", records)
            row_counts['PENALTY_KICKS'] = len(records)
            
            # Restore original CSV_DIR
            populate_worldcup_db.CSV_DIR = original_csv_dir
            
            total_rows = sum(row_counts.values())
            return True, f"Database repopulated successfully ({total_rows} total rows)", row_counts
            
        except ImportError as e:
            return False, f"Could not import populate_worldcup_db.py: {e}\nMake sure populate_worldcup_db.py is in the same directory as main.py", {}
        except Exception as e:
            return False, f"Error repopulating database: {e}", row_counts
    
    def reset_database(self, progress_callback=None) -> Tuple[bool, str]:
        """
        Reset database: delete all data then repopulate.
        
        Args:
            progress_callback: Optional function(message) for progress updates
            
        Returns:
            Tuple of (success, message)
        """
        # Step 1: Delete all data
        if progress_callback:
            progress_callback("Step 1/2: Deleting existing data...")
        
        success, msg = self.delete_all_data()
        if not success:
            return False, msg
        
        # Step 2: Repopulate
        if progress_callback:
            progress_callback("Step 2/2: Repopulating from CSV files...")
        
        success, msg, _ = self.repopulate_database(progress_callback)
        return success, msg