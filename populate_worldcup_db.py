#!/usr/bin/env python3
"""
World Cup Database Population Script
=====================================
This script populates a Microsoft SQL Server database with FIFA World Cup data
from CSV files obtained from https://github.com/jfjelstul/worldcup

Requirements:
- pymssql library (pip install pymssql --break-system-packages)
- CSV files in ./csv/ directory

Expected CSV files (from https://github.com/jfjelstul/worldcup/tree/master/data-csv):
  1. confederations.csv      - Confederation lookup data
  2. teams.csv               - Team data (also used to derive country_id for other tables)
  3. players.csv             - Player biographical data
  4. managers.csv            - Manager data
  5. referees.csv            - Referee data
  6. stadiums.csv            - Stadium data (also used to derive CITIES table)
  7. tournaments.csv         - Tournament data
  8. qualified_teams.csv     - Teams qualified for each tournament
  9. squads.csv              - Tournament squad compositions (also derives PLAYER_POSITIONS)
  10. tournament_standings.csv - Final tournament standings
  11. award_winners.csv      - Award winners (also derives AWARDS table if awards.csv missing)
  12. awards.csv             - Award definitions
  13. matches.csv            - Match data
  14. manager_appearances.csv - Manager-match relationships
  15. player_appearances.csv - Player-match relationships (also derives PLAYER_POSITIONS)
  16. referee_appearances.csv - ONLY used to populate referee_id in MATCHES table
  17. goals.csv              - Goal events
  18. bookings.csv           - Booking events (yellow/red cards)
  19. substitutions.csv      - Substitution events
  20. penalty_kicks.csv      - Penalty kick events (in shootouts)

Database Tables Populated (22 tables):
  CONFEDERATIONS, PLAYER_POSITIONS, AWARDS, TEAMS, PLAYERS, CITIES, MANAGERS,
  REFEREES, STADIUMS, TOURNAMENTS, STAGE_HIERARCHY, QUALIFIED_TEAMS, SQUADS, TOURNAMENT_STANDINGS,
  AWARD_WINNERS, MATCHES, MANAGER_APPEARANCES, PLAYER_APPEARANCES, GOALS,
  BOOKINGS, SUBSTITUTIONS, PENALTY_KICKS

Usage:
    1. Update DB_CONFIG with your username and password
    2. Place all CSV files in ./csv/ directory
    3. Run: python populate_worldcup_db.py

Author: Generated for CS3380 Database Course
"""

import csv
import os
import sys
from typing import Dict, List, Set, Tuple, Any, Optional
import pymssql

# =============================================================================
# Database Configuration
# =============================================================================

# import DB_CONFIG from config module
from interface.config import DB_CONFIG

CSV_DIR = "./csv"  # Default, can be overridden by command line args

# =============================================================================
# Utility Functions
# =============================================================================

def clean_value(value: Any) -> Any:
    """Clean a value for database insertion."""
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        if value == '' or value.lower() in ('not applicable', 'not available', 'na', 'n/a'):
            return None
    return value

def to_int(value: Any) -> Optional[int]:
    """Convert value to integer, return None if not possible."""
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        if value == '' or value.lower() in ('not applicable', 'not available', 'na', 'n/a'):
            return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None

def to_bit(value: Any) -> Optional[int]:
    """Convert value to BIT (0 or 1), return None if not possible."""
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        if value == '' or value.lower() in ('not applicable', 'not available', 'na', 'n/a'):
            return None
    try:
        return 1 if int(value) else 0
    except (ValueError, TypeError):
        return None

def read_csv(filename: str) -> List[Dict[str, str]]:
    """Read a CSV file and return a list of dictionaries."""
    filepath = os.path.join(CSV_DIR, filename)
    if not os.path.exists(filepath):
        print(f"WARNING: CSV file not found: {filepath}")
        return []
    
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        return list(reader)

def execute_many(cursor, query: str, data: List[Tuple], batch_size: int = 1000):
    """Execute insert statements in batches for better performance."""
    for i in range(0, len(data), batch_size):
        batch = data[i:i + batch_size]
        cursor.executemany(query, batch)
        print(f"  Inserted batch {i//batch_size + 1} ({len(batch)} rows)")

# =============================================================================
# Data Extraction Functions
# =============================================================================

def extract_confederations(teams_data: List[Dict]) -> List[Tuple]:
    """Extract unique confederations from teams data."""
    confederations = {}
    for row in teams_data:
        conf_id = clean_value(row.get('confederation_id'))
        if conf_id and conf_id not in confederations:
            confederations[conf_id] = (
                conf_id,
                clean_value(row.get('confederation_name')),
                clean_value(row.get('confederation_code')),
                None  # confederation_wikipedia - not in teams.csv
            )
    return list(confederations.values())

def extract_confederations_from_csv() -> List[Tuple]:
    """Extract confederations directly from confederations.csv."""
    data = read_csv('confederations.csv')
    result = []
    for row in data:
        result.append((
            clean_value(row.get('confederation_id')),
            clean_value(row.get('confederation_name')),
            clean_value(row.get('confederation_code')),
            clean_value(row.get('confederation_wikipedia_link'))
        ))
    return result

def extract_player_positions(appearances_data: List[Dict], squads_data: List[Dict]) -> List[Tuple]:
    """Extract unique player positions from player_appearances and squads data."""
    positions = {}
    
    for row in appearances_data:
        pos_code = clean_value(row.get('position_code'))
        pos_name = clean_value(row.get('position_name'))
        if pos_code and pos_code not in positions:
            positions[pos_code] = (pos_code, pos_name)
    
    for row in squads_data:
        pos_code = clean_value(row.get('position_code'))
        pos_name = clean_value(row.get('position_name'))
        if pos_code and pos_code not in positions:
            positions[pos_code] = (pos_code, pos_name)
    
    return list(positions.values())

def extract_awards_from_csv() -> List[Tuple]:
    """Extract awards from awards.csv."""
    data = read_csv('awards.csv')
    result = []
    for row in data:
        result.append((
            clean_value(row.get('award_id')),
            clean_value(row.get('award_name')),
            clean_value(row.get('award_description')),
            to_int(row.get('year_introduced'))
        ))
    return result

def extract_awards_from_winners(winners_data: List[Dict]) -> List[Tuple]:
    """Extract unique awards from award_winners data if awards.csv not available."""
    awards = {}
    for row in winners_data:
        award_id = clean_value(row.get('award_id'))
        if award_id and award_id not in awards:
            awards[award_id] = (
                award_id,
                clean_value(row.get('award_name')),
                None,  # description
                None   # year_introduced
            )
    return list(awards.values())

def extract_teams(teams_data: List[Dict]) -> List[Tuple]:
    """Extract teams data."""
    result = []
    for row in teams_data:
        result.append((
            clean_value(row.get('team_id')),
            clean_value(row.get('team_name')),
            clean_value(row.get('team_code')),
            to_bit(row.get('mens_team')),
            to_bit(row.get('womens_team')),
            clean_value(row.get('federation_name')),
            clean_value(row.get('region_name')),
            clean_value(row.get('mens_team_wikipedia_link')),
            clean_value(row.get('womens_team_wikipedia_link')),
            clean_value(row.get('federation_wikipedia_link')),
            clean_value(row.get('confederation_id'))
        ))
    return result

def extract_players(players_data: List[Dict]) -> List[Tuple]:
    """Extract players data."""
    result = []
    for row in players_data:
        result.append((
            clean_value(row.get('player_id')),
            clean_value(row.get('family_name')),
            clean_value(row.get('given_name')),
            clean_value(row.get('birth_date')),
            to_bit(row.get('female')),
            to_bit(row.get('goal_keeper')),
            to_bit(row.get('defender')),
            to_bit(row.get('midfielder')),
            to_bit(row.get('forward')),
            clean_value(row.get('player_wikipedia_link'))
        ))
    return result

def extract_cities(stadiums_data: List[Dict], teams_data: List[Dict]) -> List[Tuple]:
    """Extract unique cities from stadiums data. Creates city_id from city_name."""
    # Build a mapping from country_name to team_id
    country_to_team = {}
    for row in teams_data:
        team_name = clean_value(row.get('team_name'))
        team_id = clean_value(row.get('team_id'))
        if team_name and team_id:
            country_to_team[team_name] = team_id
    
    cities = {}
    for row in stadiums_data:
        city_name = clean_value(row.get('city_name'))
        country_name = clean_value(row.get('country_name'))
        city_wiki = clean_value(row.get('city_wikipedia_link'))
        
        if city_name and city_name not in cities:
            # Generate city_id from city_name (sanitized)
            city_id = f"C-{city_name.replace(' ', '_').replace(',', '').replace('.', '')[:30]}"
            country_id = country_to_team.get(country_name)
            
            if country_id:  # Only add if we can map to a team
                cities[city_name] = (city_id, city_name, city_wiki, country_id)
    
    return list(cities.values())

def extract_managers(managers_data: List[Dict], teams_data: List[Dict]) -> List[Tuple]:
    """Extract managers data."""
    # Build a mapping from country_name to team_id
    country_to_team = {}
    for row in teams_data:
        team_name = clean_value(row.get('team_name'))
        team_id = clean_value(row.get('team_id'))
        if team_name and team_id:
            country_to_team[team_name] = team_id
    
    result = []
    for row in managers_data:
        country_name = clean_value(row.get('country_name'))
        country_id = country_to_team.get(country_name)
        
        result.append((
            clean_value(row.get('manager_id')),
            clean_value(row.get('family_name')),
            clean_value(row.get('given_name')),
            to_bit(row.get('female')),
            country_id,
            clean_value(row.get('manager_wikipedia_link'))
        ))
    return result

def extract_referees(referees_data: List[Dict], teams_data: List[Dict], 
                     referee_appearances_data: List[Dict] = None) -> List[Tuple]:
    """Extract referees data. Also checks referee_appearances for any missing referees."""
    # Build a mapping from country_name to team_id
    country_to_team = {}
    for row in teams_data:
        team_name = clean_value(row.get('team_name'))
        team_id = clean_value(row.get('team_id'))
        if team_name and team_id:
            country_to_team[team_name] = team_id
    
    result = []
    seen_ids = set()
    
    # Process main referees data
    for row in referees_data:
        ref_id = clean_value(row.get('referee_id'))
        if not ref_id or ref_id in seen_ids:
            continue
        seen_ids.add(ref_id)
        
        country_name = clean_value(row.get('country_name'))
        country_id = country_to_team.get(country_name)
        
        result.append((
            ref_id,
            clean_value(row.get('family_name')),
            clean_value(row.get('given_name')),
            to_bit(row.get('female')),
            country_id,
            clean_value(row.get('confederation_id')),
            clean_value(row.get('referee_wikipedia_link'))
        ))
    
    # Check referee_appearances for any referees not in main referees data
    if referee_appearances_data:
        for row in referee_appearances_data:
            ref_id = clean_value(row.get('referee_id'))
            if not ref_id or ref_id in seen_ids:
                continue
            seen_ids.add(ref_id)
            
            country_name = clean_value(row.get('country_name'))
            country_id = country_to_team.get(country_name)
            
            result.append((
                ref_id,
                clean_value(row.get('family_name')),
                clean_value(row.get('given_name')),
                None,  # female - not in appearances data
                country_id,
                clean_value(row.get('confederation_id')),
                None   # wikipedia link - not in appearances data
            ))
    
    return result

def extract_stadiums(stadiums_data: List[Dict], city_mapping: Dict[str, str]) -> List[Tuple]:
    """Extract stadiums data."""
    result = []
    for row in stadiums_data:
        city_name = clean_value(row.get('city_name'))
        city_id = city_mapping.get(city_name)
        
        result.append((
            clean_value(row.get('stadium_id')),
            clean_value(row.get('stadium_name')),
            city_id,
            to_int(row.get('stadium_capacity')),
            clean_value(row.get('stadium_wikipedia_link'))
        ))
    return result

def extract_tournaments(tournaments_data: List[Dict], teams_data: List[Dict]) -> List[Tuple]:
    """Extract tournaments data."""
    # Build mapping from team_name to team_id
    team_name_to_id = {}
    for row in teams_data:
        team_name = clean_value(row.get('team_name'))
        team_id = clean_value(row.get('team_id'))
        if team_name and team_id:
            team_name_to_id[team_name] = team_id
    
    result = []
    for row in tournaments_data:
        host_country = clean_value(row.get('host_country'))
        winner = clean_value(row.get('winner'))
        
        host_team_id = team_name_to_id.get(host_country)
        winner_team_id = team_name_to_id.get(winner)
        
        result.append((
            clean_value(row.get('tournament_id')),
            clean_value(row.get('tournament_name')),
            clean_value(row.get('start_date')),
            clean_value(row.get('end_date')),
            to_int(row.get('year')),
            to_bit(row.get('host_won')),
            to_int(row.get('count_teams')),
            to_bit(row.get('group_stage')),
            to_bit(row.get('second_group_stage')),
            to_bit(row.get('final_round')),
            to_bit(row.get('round_of_16')),
            to_bit(row.get('quarter_finals')),
            to_bit(row.get('semi_finals')),
            to_bit(row.get('third_place_match')),
            to_bit(row.get('final')),
            host_team_id,
            winner_team_id
        ))
    return result

def extract_qualified_teams(qualified_data: List[Dict]) -> List[Tuple]:
    """Extract qualified teams data."""
    result = []
    seen = set()
    for row in qualified_data:
        key = (clean_value(row.get('tournament_id')), clean_value(row.get('team_id')))
        if key not in seen and key[0] and key[1]:
            seen.add(key)
            result.append((
                clean_value(row.get('tournament_id')),
                clean_value(row.get('team_id')),
                clean_value(row.get('performance'))
            ))
    return result

def extract_squads(squads_data: List[Dict]) -> List[Tuple]:
    """Extract squads data."""
    result = []
    seen = set()
    for row in squads_data:
        key = (
            clean_value(row.get('tournament_id')),
            clean_value(row.get('team_id')),
            clean_value(row.get('player_id'))
        )
        if key not in seen and all(key):
            seen.add(key)
            result.append((
                clean_value(row.get('tournament_id')),
                clean_value(row.get('team_id')),
                clean_value(row.get('player_id')),
                to_int(row.get('shirt_number')),
                clean_value(row.get('position_code'))
            ))
    return result

def extract_tournament_standings(standings_data: List[Dict]) -> List[Tuple]:
    """Extract tournament standings data."""
    result = []
    seen = set()
    for row in standings_data:
        key = (clean_value(row.get('tournament_id')), clean_value(row.get('team_id')))
        if key not in seen and key[0] and key[1]:
            seen.add(key)
            result.append((
                clean_value(row.get('tournament_id')),
                clean_value(row.get('team_id')),
                to_int(row.get('position'))
            ))
    return result

def extract_award_winners(winners_data: List[Dict]) -> List[Tuple]:
    """Extract award winners data."""
    result = []
    seen = set()
    for row in winners_data:
        key = (
            clean_value(row.get('tournament_id')),
            clean_value(row.get('award_id')),
            clean_value(row.get('player_id'))
        )
        if key not in seen and all(key):
            seen.add(key)
            result.append((
                clean_value(row.get('tournament_id')),
                clean_value(row.get('award_id')),
                clean_value(row.get('player_id')),
                to_bit(row.get('shared'))
            ))
    return result

def extract_matches(matches_data: List[Dict], referee_appearances: List[Dict]) -> List[Tuple]:
    """Extract matches data, including referee_id from referee_appearances."""
    # Build mapping from match_id to referee_id
    match_to_referee = {}
    for row in referee_appearances:
        match_id = clean_value(row.get('match_id'))
        referee_id = clean_value(row.get('referee_id'))
        if match_id and referee_id:
            match_to_referee[match_id] = referee_id
    
    result = []
    for row in matches_data:
        match_id = clean_value(row.get('match_id'))
        referee_id = match_to_referee.get(match_id)
        
        result.append((
            match_id,
            clean_value(row.get('tournament_id')),
            clean_value(row.get('match_name')),
            clean_value(row.get('stage_name')),
            clean_value(row.get('group_name')),
            to_bit(row.get('replayed')),
            to_bit(row.get('replay')),
            clean_value(row.get('match_date')),
            clean_value(row.get('match_time')),
            clean_value(row.get('stadium_id')),
            clean_value(row.get('home_team_id')),
            clean_value(row.get('away_team_id')),
            referee_id,
            to_int(row.get('home_team_score')),
            to_int(row.get('away_team_score')),
            to_bit(row.get('extra_time')),
            to_bit(row.get('penalty_shootout')),
            to_int(row.get('score_penalties')),
            to_int(row.get('home_team_score_penalties')),
            to_int(row.get('away_team_score_penalties'))
        ))
    return result

def extract_manager_appearances(appearances_data: List[Dict]) -> List[Tuple]:
    """Extract manager appearances data."""
    result = []
    seen = set()
    for row in appearances_data:
        key = (
            clean_value(row.get('match_id')),
            clean_value(row.get('team_id')),
            clean_value(row.get('manager_id'))
        )
        if key not in seen and all(key):
            seen.add(key)
            result.append(key)
    return result

def extract_player_appearances(appearances_data: List[Dict]) -> List[Tuple]:
    """Extract player appearances data."""
    result = []
    seen = set()
    for row in appearances_data:
        key = (clean_value(row.get('match_id')), clean_value(row.get('player_id')))
        if key not in seen and key[0] and key[1]:
            seen.add(key)
            result.append((
                clean_value(row.get('match_id')),
                clean_value(row.get('player_id')),
                to_bit(row.get('starter')),
                to_bit(row.get('substitute')),
                clean_value(row.get('position_code'))
            ))
    return result

def extract_goals(goals_data: List[Dict]) -> List[Tuple]:
    """Extract goals data."""
    result = []
    for row in goals_data:
        result.append((
            clean_value(row.get('goal_id')),
            clean_value(row.get('match_id')),
            clean_value(row.get('player_id')),
            to_int(row.get('minute_regulation')),
            to_int(row.get('minute_stoppage')),
            clean_value(row.get('match_period')),
            to_bit(row.get('own_goal')),
            to_bit(row.get('penalty'))
        ))
    return result

def extract_bookings(bookings_data: List[Dict]) -> List[Tuple]:
    """Extract bookings data."""
    result = []
    for row in bookings_data:
        result.append((
            clean_value(row.get('booking_id')),
            clean_value(row.get('match_id')),
            clean_value(row.get('player_id')),
            to_int(row.get('minute_regulation')),
            to_int(row.get('minute_stoppage')),
            clean_value(row.get('match_period')),
            to_bit(row.get('yellow_card')),
            to_bit(row.get('red_card')),
            to_bit(row.get('second_yellow_card')),
            to_bit(row.get('sending_off'))
        ))
    return result

def extract_substitutions(substitutions_data: List[Dict]) -> List[Tuple]:
    """Extract substitutions data.
    
    Each row in the CSV has a unique substitution_id, with going_off=1 for the 
    player leaving and coming_on=1 for the player entering.
    """
    result = []
    for row in substitutions_data:
        sub_id = clean_value(row.get('substitution_id'))
        if not sub_id:
            continue
        
        result.append((
            sub_id,
            clean_value(row.get('match_id')),
            clean_value(row.get('player_id')),
            to_bit(row.get('going_off')),
            to_bit(row.get('coming_on')),
            to_int(row.get('minute_regulation')),
            to_int(row.get('minute_stoppage')),
            clean_value(row.get('match_period'))
        ))
    return result

def extract_penalty_kicks(penalty_data: List[Dict]) -> List[Tuple]:
    """Extract penalty kicks data."""
    result = []
    for row in penalty_data:
        result.append((
            clean_value(row.get('penalty_kick_id')),
            clean_value(row.get('match_id')),
            clean_value(row.get('player_id')),
            to_bit(row.get('converted'))
        ))
    return result

# =============================================================================
# Database Population Functions
# =============================================================================

def populate_database():
    """Main function to populate the database."""
    
    print("=" * 60)
    print("World Cup Database Population Script")
    print("=" * 60)
    
    # Check if credentials are set
    if not DB_CONFIG['user'] or not DB_CONFIG['password']:
        print("\nERROR: Please update DB_CONFIG with your username and password!")
        print("Edit the script and set 'user' and 'password' in DB_CONFIG.")
        sys.exit(1)
    
    # Check if CSV directory exists
    if not os.path.exists(CSV_DIR):
        print(f"\nERROR: CSV directory '{CSV_DIR}' not found!")
        print("Please ensure all CSV files are in the ./csv/ directory.")
        sys.exit(1)
    
    print(f"\nConnecting to database: {DB_CONFIG['server']}...")
    
    try:
        conn = pymssql.connect(
            server=DB_CONFIG['server'],
            database=DB_CONFIG['database'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )
        cursor = conn.cursor()
        print("Connected successfully!")
        
    except Exception as e:
        print(f"ERROR: Failed to connect to database: {e}")
        sys.exit(1)
    
    try:
        # Read all CSV files
        print("\n" + "-" * 60)
        print("Reading CSV files...")
        print("-" * 60)
        
        teams_data = read_csv('teams.csv')
        print(f"  teams.csv: {len(teams_data)} rows")
        
        players_data = read_csv('players.csv')
        print(f"  players.csv: {len(players_data)} rows")
        
        managers_data = read_csv('managers.csv')
        print(f"  managers.csv: {len(managers_data)} rows")
        
        referees_data = read_csv('referees.csv')
        print(f"  referees.csv: {len(referees_data)} rows")
        
        stadiums_data = read_csv('stadiums.csv')
        print(f"  stadiums.csv: {len(stadiums_data)} rows")
        
        tournaments_data = read_csv('tournaments.csv')
        print(f"  tournaments.csv: {len(tournaments_data)} rows")
        
        qualified_data = read_csv('qualified_teams.csv')
        print(f"  qualified_teams.csv: {len(qualified_data)} rows")
        
        squads_data = read_csv('squads.csv')
        print(f"  squads.csv: {len(squads_data)} rows")
        
        standings_data = read_csv('tournament_standings.csv')
        print(f"  tournament_standings.csv: {len(standings_data)} rows")
        
        winners_data = read_csv('award_winners.csv')
        print(f"  award_winners.csv: {len(winners_data)} rows")
        
        awards_data = read_csv('awards.csv')
        print(f"  awards.csv: {len(awards_data)} rows")
        
        confederations_data = read_csv('confederations.csv')
        print(f"  confederations.csv: {len(confederations_data)} rows")
        
        matches_data = read_csv('matches.csv')
        print(f"  matches.csv: {len(matches_data)} rows")
        
        manager_appearances_data = read_csv('manager_appearances.csv')
        print(f"  manager_appearances.csv: {len(manager_appearances_data)} rows")
        
        player_appearances_data = read_csv('player_appearances.csv')
        print(f"  player_appearances.csv: {len(player_appearances_data)} rows")
        
        referee_appearances_data = read_csv('referee_appearances.csv')
        print(f"  referee_appearances.csv: {len(referee_appearances_data)} rows")
        
        goals_data = read_csv('goals.csv')
        print(f"  goals.csv: {len(goals_data)} rows")
        
        bookings_data = read_csv('bookings.csv')
        print(f"  bookings.csv: {len(bookings_data)} rows")
        
        substitutions_data = read_csv('substitutions.csv')
        print(f"  substitutions.csv: {len(substitutions_data)} rows")
        
        penalty_data = read_csv('penalty_kicks.csv')
        print(f"  penalty_kicks.csv: {len(penalty_data)} rows")
        
        # =====================================================================
        # 1. Populate CONFEDERATIONS
        # =====================================================================
        print("\n" + "-" * 60)
        print("1. Populating CONFEDERATIONS...")
        print("-" * 60)
        
        if confederations_data:
            conf_records = extract_confederations_from_csv()
        else:
            conf_records = extract_confederations(teams_data)
        
        if conf_records:
            cursor.executemany(
                """INSERT INTO CONFEDERATIONS 
                   (confederation_id, confederation_name, confederation_code, confederation_wikipedia)
                   VALUES (%s, %s, %s, %s)""",
                conf_records
            )
            conn.commit()
            print(f"  Inserted {len(conf_records)} confederations")
        
        # =====================================================================
        # 2. Populate PLAYER_POSITIONS
        # =====================================================================
        print("\n" + "-" * 60)
        print("2. Populating PLAYER_POSITIONS...")
        print("-" * 60)
        
        position_records = extract_player_positions(player_appearances_data, squads_data)
        if position_records:
            cursor.executemany(
                """INSERT INTO PLAYER_POSITIONS (position_code, position_name)
                   VALUES (%s, %s)""",
                position_records
            )
            conn.commit()
            print(f"  Inserted {len(position_records)} positions")
        
        # =====================================================================
        # 3. Populate AWARDS
        # =====================================================================
        print("\n" + "-" * 60)
        print("3. Populating AWARDS...")
        print("-" * 60)
        
        if awards_data:
            award_records = extract_awards_from_csv()
        else:
            award_records = extract_awards_from_winners(winners_data)
        
        if award_records:
            cursor.executemany(
                """INSERT INTO AWARDS (award_id, award_name, award_description, year_introduced)
                   VALUES (%s, %s, %s, %s)""",
                award_records
            )
            conn.commit()
            print(f"  Inserted {len(award_records)} awards")
        
        # =====================================================================
        # 4. Populate TEAMS
        # =====================================================================
        print("\n" + "-" * 60)
        print("4. Populating TEAMS...")
        print("-" * 60)
        
        team_records = extract_teams(teams_data)
        if team_records:
            cursor.executemany(
                """INSERT INTO TEAMS 
                   (team_id, team_name, team_code, mens_team, womens_team,
                    federation_name, region_name, mens_team_wikipedia_link,
                    womens_team_wikipedia_link, federation_wikipedia_link, confederation_id)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                team_records
            )
            conn.commit()
            print(f"  Inserted {len(team_records)} teams")
        
        # =====================================================================
        # 5. Populate PLAYERS
        # =====================================================================
        print("\n" + "-" * 60)
        print("5. Populating PLAYERS...")
        print("-" * 60)
        
        player_records = extract_players(players_data)
        if player_records:
            execute_many(
                cursor,
                """INSERT INTO PLAYERS 
                   (player_id, family_name, given_name, birth_date, female,
                    goal_keeper, defender, midfielder, forward, player_wikipedia_link)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                player_records
            )
            conn.commit()
            print(f"  Total inserted: {len(player_records)} players")
        
        # =====================================================================
        # 6. Populate CITIES
        # =====================================================================
        print("\n" + "-" * 60)
        print("6. Populating CITIES...")
        print("-" * 60)
        
        city_records = extract_cities(stadiums_data, teams_data)
        city_mapping = {record[1]: record[0] for record in city_records}  # city_name -> city_id
        
        if city_records:
            cursor.executemany(
                """INSERT INTO CITIES (city_id, city_name, city_wikipedia_link, country_id)
                   VALUES (%s, %s, %s, %s)""",
                city_records
            )
            conn.commit()
            print(f"  Inserted {len(city_records)} cities")
        
        # =====================================================================
        # 7. Populate MANAGERS
        # =====================================================================
        print("\n" + "-" * 60)
        print("7. Populating MANAGERS...")
        print("-" * 60)
        
        manager_records = extract_managers(managers_data, teams_data)
        if manager_records:
            cursor.executemany(
                """INSERT INTO MANAGERS 
                   (manager_id, family_name, given_name, female, country_id, manager_wikipedia_link)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                manager_records
            )
            conn.commit()
            print(f"  Inserted {len(manager_records)} managers")
        
        # =====================================================================
        # 8. Populate REFEREES
        # =====================================================================
        print("\n" + "-" * 60)
        print("8. Populating REFEREES...")
        print("-" * 60)
        
        referee_records = extract_referees(referees_data, teams_data, referee_appearances_data)
        if referee_records:
            cursor.executemany(
                """INSERT INTO REFEREES 
                   (referee_id, family_name, given_name, female, country_id, 
                    confederation_id, referee_wikipedia_link)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                referee_records
            )
            conn.commit()
            print(f"  Inserted {len(referee_records)} referees")
        
        # =====================================================================
        # 9. Populate STADIUMS
        # =====================================================================
        print("\n" + "-" * 60)
        print("9. Populating STADIUMS...")
        print("-" * 60)
        
        stadium_records = extract_stadiums(stadiums_data, city_mapping)
        if stadium_records:
            cursor.executemany(
                """INSERT INTO STADIUMS 
                   (stadium_id, stadium_name, city_id, stadium_capacity, stadium_wikipedia_link)
                   VALUES (%s, %s, %s, %s, %s)""",
                stadium_records
            )
            conn.commit()
            print(f"  Inserted {len(stadium_records)} stadiums")
        
        # =====================================================================
        # 10. Populate TOURNAMENTS
        # =====================================================================
        print("\n" + "-" * 60)
        print("10. Populating TOURNAMENTS...")
        print("-" * 60)
        
        tournament_records = extract_tournaments(tournaments_data, teams_data)
        if tournament_records:
            cursor.executemany(
                """INSERT INTO TOURNAMENTS 
                   (tournament_id, tournament_name, start_date, end_date, year, host_won,
                    count_teams, group_stage, second_group_stage, final_round, round_of_16,
                    quarter_finals, semi_finals, third_place_match, final,
                    host_team_id, winner_team_id)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                tournament_records
            )
            conn.commit()
            print(f"  Inserted {len(tournament_records)} tournaments")

        # =====================================================================
        # 11. Populate STAGE_HIERARCHY (manual data, not from CSV)
        # Must be before QUALIFIED_TEAMS and MATCHES due to FK constraints
        # =====================================================================
        print("\n" + "-" * 60)
        print("11. Populating STAGE_HIERARCHY...")
        print("-" * 60)
        
        # All stage values found in the CSV data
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
        cursor.executemany(
            """INSERT INTO STAGE_HIERARCHY (stage_name, stage_level)
               VALUES (%s, %s)""",
            stage_records
        )
        conn.commit()
        print(f"  Inserted {len(stage_records)} stage hierarchy entries")
        
        # =====================================================================
        # 12. Populate QUALIFIED_TEAMS
        # =====================================================================
        print("\n" + "-" * 60)
        print("12. Populating QUALIFIED_TEAMS...")
        print("-" * 60)
        
        qualified_records = extract_qualified_teams(qualified_data)
        if qualified_records:
            cursor.executemany(
                """INSERT INTO QUALIFIED_TEAMS (tournament_id, team_id, performance)
                   VALUES (%s, %s, %s)""",
                qualified_records
            )
            conn.commit()
            print(f"  Inserted {len(qualified_records)} qualified teams")
        
        # =====================================================================
        # 13. Populate SQUADS
        # =====================================================================
        print("\n" + "-" * 60)
        print("13. Populating SQUADS...")
        print("-" * 60)
        
        squad_records = extract_squads(squads_data)
        if squad_records:
            execute_many(
                cursor,
                """INSERT INTO SQUADS 
                   (tournament_id, team_id, player_id, shirt_number, position_code)
                   VALUES (%s, %s, %s, %s, %s)""",
                squad_records
            )
            conn.commit()
            print(f"  Total inserted: {len(squad_records)} squad entries")
        
        # =====================================================================
        # 14. Populate TOURNAMENT_STANDINGS
        # =====================================================================
        print("\n" + "-" * 60)
        print("14. Populating TOURNAMENT_STANDINGS...")
        print("-" * 60)
        
        standing_records = extract_tournament_standings(standings_data)
        if standing_records:
            cursor.executemany(
                """INSERT INTO TOURNAMENT_STANDINGS (tournament_id, team_id, position)
                   VALUES (%s, %s, %s)""",
                standing_records
            )
            conn.commit()
            print(f"  Inserted {len(standing_records)} standings")
        
        # =====================================================================
        # 15. Populate AWARD_WINNERS
        # =====================================================================
        print("\n" + "-" * 60)
        print("15. Populating AWARD_WINNERS...")
        print("-" * 60)
        
        winner_records = extract_award_winners(winners_data)
        if winner_records:
            cursor.executemany(
                """INSERT INTO AWARD_WINNERS (tournament_id, award_id, player_id, shared)
                   VALUES (%s, %s, %s, %s)""",
                winner_records
            )
            conn.commit()
            print(f"  Inserted {len(winner_records)} award winners")
        
        # =====================================================================
        # 16. Populate MATCHES
        # =====================================================================
        print("\n" + "-" * 60)
        print("16. Populating MATCHES...")
        print("-" * 60)
        
        match_records = extract_matches(matches_data, referee_appearances_data)
        if match_records:
            execute_many(
                cursor,
                """INSERT INTO MATCHES 
                   (match_id, tournament_id, match_name, stage_name, group_name,
                    replayed, replay, match_date, match_time, stadium_id,
                    home_team_id, away_team_id, referee_id, home_team_score, away_team_score,
                    extra_time, penalty_shootout, score_penalties,
                    home_team_score_penalties, away_team_score_penalties)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                match_records
            )
            conn.commit()
            print(f"  Total inserted: {len(match_records)} matches")
        
        # =====================================================================
        # 17. Populate MANAGER_APPEARANCES
        # =====================================================================
        print("\n" + "-" * 60)
        print("17. Populating MANAGER_APPEARANCES...")
        print("-" * 60)
        
        mgr_appearance_records = extract_manager_appearances(manager_appearances_data)
        if mgr_appearance_records:
            execute_many(
                cursor,
                """INSERT INTO MANAGER_APPEARANCES (match_id, team_id, manager_id)
                   VALUES (%s, %s, %s)""",
                mgr_appearance_records
            )
            conn.commit()
            print(f"  Total inserted: {len(mgr_appearance_records)} manager appearances")
        
        # =====================================================================
        # 18. Populate PLAYER_APPEARANCES
        # =====================================================================
        print("\n" + "-" * 60)
        print("18. Populating PLAYER_APPEARANCES...")
        print("-" * 60)
        
        player_appearance_records = extract_player_appearances(player_appearances_data)
        if player_appearance_records:
            execute_many(
                cursor,
                """INSERT INTO PLAYER_APPEARANCES 
                   (match_id, player_id, starter, substitute, position_code)
                   VALUES (%s, %s, %s, %s, %s)""",
                player_appearance_records
            )
            conn.commit()
            print(f"  Total inserted: {len(player_appearance_records)} player appearances")
        
        # =====================================================================
        # 19. Populate GOALS
        # =====================================================================
        print("\n" + "-" * 60)
        print("19. Populating GOALS...")
        print("-" * 60)
        
        goal_records = extract_goals(goals_data)
        if goal_records:
            execute_many(
                cursor,
                """INSERT INTO GOALS 
                   (goal_id, match_id, player_id, minute_regulation, minute_stoppage,
                    match_period, own_goal, penalty)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                goal_records
            )
            conn.commit()
            print(f"  Total inserted: {len(goal_records)} goals")
        
        # =====================================================================
        # 20. Populate BOOKINGS
        # =====================================================================
        print("\n" + "-" * 60)
        print("20. Populating BOOKINGS...")
        print("-" * 60)
        
        booking_records = extract_bookings(bookings_data)
        if booking_records:
            execute_many(
                cursor,
                """INSERT INTO BOOKINGS 
                   (booking_id, match_id, player_id, minute_regulation, minute_stoppage,
                    match_period, yellow_card, red_card, second_yellow_card, sending_off)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                booking_records
            )
            conn.commit()
            print(f"  Total inserted: {len(booking_records)} bookings")
        
        # =====================================================================
        # 21. Populate SUBSTITUTIONS
        # =====================================================================
        print("\n" + "-" * 60)
        print("21. Populating SUBSTITUTIONS...")
        print("-" * 60)
        
        sub_records = extract_substitutions(substitutions_data)
        if sub_records:
            execute_many(
                cursor,
                """INSERT INTO SUBSTITUTIONS 
                   (substitution_id, match_id, player_id, going_off, coming_on,
                    minute_regulation, minute_stoppage, match_period)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                sub_records
            )
            conn.commit()
            print(f"  Total inserted: {len(sub_records)} substitutions")
        
        # =====================================================================
        # 22. Populate PENALTY_KICKS
        # =====================================================================
        print("\n" + "-" * 60)
        print("22. Populating PENALTY_KICKS...")
        print("-" * 60)
        
        pk_records = extract_penalty_kicks(penalty_data)
        if pk_records:
            cursor.executemany(
                """INSERT INTO PENALTY_KICKS (penalty_kick_id, match_id, player_id, converted)
                   VALUES (%s, %s, %s, %s)""",
                pk_records
            )
            conn.commit()
            print(f"  Inserted {len(pk_records)} penalty kicks")
        
        # =====================================================================
        # Summary
        # =====================================================================
        print("\n" + "=" * 60)
        print("DATABASE POPULATION COMPLETE!")
        print("=" * 60)
        
        # Verification queries
        print("\nVerification - Row counts:")
        tables = [
            'CONFEDERATIONS', 'PLAYER_POSITIONS', 'AWARDS', 'TEAMS', 'PLAYERS',
            'CITIES', 'MANAGERS', 'REFEREES', 'STADIUMS', 'TOURNAMENTS',
            'STAGE_HIERARCHY', 'QUALIFIED_TEAMS', 'SQUADS', 'TOURNAMENT_STANDINGS', 
            'AWARD_WINNERS', 'MATCHES', 'MANAGER_APPEARANCES', 'PLAYER_APPEARANCES', 
            'GOALS', 'BOOKINGS', 'SUBSTITUTIONS', 'PENALTY_KICKS'
        ]
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f"  {table}: {count} rows")
        
    except Exception as e:
        print(f"\nERROR: {e}")
        conn.rollback()
        raise
    
    finally:
        cursor.close()
        conn.close()
        print("\nDatabase connection closed.")

# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Populate World Cup database from CSV files')
    parser.add_argument('--verify-only', action='store_true', 
                        help='Only verify row counts, do not insert data')
    parser.add_argument('--csv-dir', default='./csv',
                        help='Directory containing CSV files (default: ./csv)')
    parser.add_argument('--user', help='Database username')
    parser.add_argument('--password', help='Database password')
    
    args = parser.parse_args()
    
    if args.csv_dir:
        CSV_DIR = args.csv_dir
    
    if args.user:
        DB_CONFIG['user'] = args.user
    if args.password:
        DB_CONFIG['password'] = args.password
    
    if args.verify_only:
        # Just verify row counts
        print("Verification mode - checking row counts only")
        if not DB_CONFIG['user'] or not DB_CONFIG['password']:
            print("ERROR: Please provide username and password")
            sys.exit(1)
        
        try:
            conn = pymssql.connect(**DB_CONFIG)
            cursor = conn.cursor()
            
            tables = [
                'CONFEDERATIONS', 'PLAYER_POSITIONS', 'AWARDS', 'TEAMS', 'PLAYERS',
                'CITIES', 'MANAGERS', 'REFEREES', 'STADIUMS', 'TOURNAMENTS',
                'STAGE_HIERARCHY', 'QUALIFIED_TEAMS', 'SQUADS', 'TOURNAMENT_STANDINGS',
                'AWARD_WINNERS', 'MATCHES', 'MANAGER_APPEARANCES', 'PLAYER_APPEARANCES',
                'GOALS', 'BOOKINGS', 'SUBSTITUTIONS', 'PENALTY_KICKS'
            ]
            
            print("\nTable Row Counts:")
            print("-" * 40)
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                print(f"  {table}: {count}")
            
            cursor.close()
            conn.close()
        except Exception as e:
            print(f"ERROR: {e}")
            sys.exit(1)
    else:
        populate_database()