"""
Queries module for the FIFA World Cup Database Query System.

Contains all predefined queries. Easily extensible - just add entries to PREDEFINED_QUERIES.
"""

from typing import Dict, Any, List, Tuple, Optional


# =============================================================================
# PREDEFINED QUERIES - Add new queries here
# =============================================================================

PREDEFINED_QUERIES: Dict[str, Dict[str, Any]] = {
    
    # =========================================================================
    # QUERY 1: Player/Team/Manager with most WC wins at standing <= N
    # =========================================================================
    '1a': {
        'name': 'Players with Most Top Finishes',
        'description': 'Players with most WC finishes at standing <= N (1=winner, 2=finalist, etc.)',
        'query': """
            WITH PlayerStandings AS (
                SELECT 
                    p.player_id,
                    p.given_name,
                    p.family_name,
                    COUNT(DISTINCT ts.tournament_id) AS top_finishes
                FROM PLAYERS p
                JOIN SQUADS s ON p.player_id = s.player_id
                JOIN TOURNAMENT_STANDINGS ts ON s.tournament_id = ts.tournament_id AND s.team_id = ts.team_id
                WHERE ts.position <= %s
                GROUP BY p.player_id, p.given_name, p.family_name
            )
            SELECT 
                player_id AS [Player ID],
                given_name AS [Given Name],
                family_name AS [Family Name],
                top_finishes AS [Top Finishes]
            FROM PlayerStandings
            ORDER BY top_finishes DESC
        """,
        'params': [{'name': 'standing', 'prompt': 'Enter standing threshold (1=winner, 2=finalist, 3=semi, 4=quarter): ', 'type': 'int'}],
        'sort_info': 'Top Finishes (descending)'
    },
    
    '1b': {
        'name': 'Teams with Most Top Finishes',
        'description': 'Teams with most WC finishes at standing <= N',
        'query': """
            SELECT
                t.team_id AS [Team ID],
                t.team_name AS [Team Name],
                COUNT(DISTINCT ts.tournament_id) AS [Top Finishes]
            FROM TEAMS t
            JOIN TOURNAMENT_STANDINGS ts ON t.team_id = ts.team_id
            WHERE ts.position <= %s
            GROUP BY t.team_id, t.team_name
            ORDER BY COUNT(DISTINCT ts.tournament_id) DESC
        """,
        'params': [{'name': 'standing', 'prompt': 'Enter standing threshold (1=winner, 2=finalist, 3=semi, 4=quarter): ', 'type': 'int'}],
        'sort_info': 'Top Finishes (descending)'
    },
    
    '1c': {
        'name': 'Managers with Most Top Finishes',
        'description': 'Managers with most WC finishes at standing <= N',
        'query': """
            WITH ManagerStandings AS (
                SELECT 
                    m.manager_id,
                    m.given_name,
                    m.family_name,
                    COUNT(DISTINCT ts.tournament_id) AS top_finishes
                FROM MANAGERS m
                JOIN MANAGER_APPEARANCES ma ON m.manager_id = ma.manager_id
                JOIN MATCHES mt ON ma.match_id = mt.match_id
                JOIN TOURNAMENT_STANDINGS ts ON mt.tournament_id = ts.tournament_id AND ma.team_id = ts.team_id
                WHERE ts.position <= %s
                GROUP BY m.manager_id, m.given_name, m.family_name
            )
            SELECT
                manager_id AS [Manager ID],
                given_name AS [Given Name],
                family_name AS [Family Name],
                top_finishes AS [Top Finishes]
            FROM ManagerStandings
            ORDER BY top_finishes DESC
        """,
        'params': [{'name': 'standing', 'prompt': 'Enter standing threshold (1=winner, 2=finalist, 3=semi, 4=quarter): ', 'type': 'int'}],
        'sort_info': 'Top Finishes (descending)'
    },
    
    # =========================================================================
    # QUERY 2: Player/Team/Manager with most card points
    # =========================================================================
    '2a': {
        'name': 'Players with Most Card Points',
        'description': 'Players ranked by card points (red=1, yellow=0.5, 2nd yellow=red)',
        'query': """
            WITH PlayerCards AS (
                SELECT 
                    p.player_id,
                    p.given_name,
                    p.family_name,
                    SUM(
                        CASE 
                            WHEN b.second_yellow_card = 1 THEN 1.0
                            WHEN b.red_card = 1 THEN 1.0
                            WHEN b.yellow_card = 1 THEN 0.5
                            ELSE 0
                        END
                    ) AS card_points
                FROM PLAYERS p
                JOIN BOOKINGS b ON p.player_id = b.player_id
                GROUP BY p.player_id, p.given_name, p.family_name
            )
            SELECT
                player_id AS [Player ID],
                given_name AS [Given Name],
                family_name AS [Family Name],
                card_points AS [Card Points]
            FROM PlayerCards
            ORDER BY card_points DESC
        """,
        'sort_info': 'Card Points (descending)'
    },
    
    '2b': {
        'name': 'Teams with Most Card Points',
        'description': 'Teams ranked by card points (red=1, yellow=0.5, 2nd yellow=red)',
        'query': """
            WITH TeamCards AS (
                SELECT 
                    t.team_id,
                    t.team_name,
                    SUM(
                        CASE 
                            WHEN b.second_yellow_card = 1 THEN 1.0
                            WHEN b.red_card = 1 THEN 1.0
                            WHEN b.yellow_card = 1 THEN 0.5
                            ELSE 0
                        END
                    ) AS card_points
                FROM TEAMS t
                JOIN SQUADS s ON t.team_id = s.team_id
                JOIN BOOKINGS b ON s.player_id = b.player_id
                JOIN MATCHES m ON b.match_id = m.match_id AND s.tournament_id = m.tournament_id
                GROUP BY t.team_id, t.team_name
            )
            SELECT
                team_id AS [Team ID],
                team_name AS [Team Name],
                card_points AS [Card Points]
            FROM TeamCards
            ORDER BY card_points DESC
        """,
        'sort_info': 'Card Points (descending)'
    },
    
    '2c': {
        'name': 'Managers with Most Card Points',
        'description': 'Managers ranked by card points from their teams (red=1, yellow=0.5)',
        'query': """
            WITH ManagerCards AS (
                SELECT 
                    m.manager_id,
                    m.given_name,
                    m.family_name,
                    SUM(
                        CASE 
                            WHEN b.second_yellow_card = 1 THEN 1.0
                            WHEN b.red_card = 1 THEN 1.0
                            WHEN b.yellow_card = 1 THEN 0.5
                            ELSE 0
                        END
                    ) AS card_points
                FROM MANAGERS m
                JOIN MANAGER_APPEARANCES ma ON m.manager_id = ma.manager_id
                JOIN MATCHES mt ON ma.match_id = mt.match_id
                JOIN SQUADS s ON mt.tournament_id = s.tournament_id AND ma.team_id = s.team_id
                JOIN BOOKINGS b ON s.player_id = b.player_id AND mt.match_id = b.match_id
                GROUP BY m.manager_id, m.given_name, m.family_name
            )
            SELECT
                manager_id AS [Manager ID],
                given_name AS [Given Name],
                family_name AS [Family Name],
                card_points AS [Card Points]
            FROM ManagerCards
            ORDER BY card_points DESC
        """,
        'sort_info': 'Card Points (descending)'
    },
    
    # =========================================================================
    # QUERY 3: Player/Team/Manager with consecutive WCs at standing <= N
    # =========================================================================
    '3a': {
        'name': 'Players with Most Consecutive Top Finishes',
        'description': 'Players with most consecutive WCs finishing at standing <= N',
        'query': """
            WITH PlayerTournamentYears AS (
                SELECT 
                    p.player_id,
                    p.given_name,
                    p.family_name,
                    t.year,
                    ROW_NUMBER() OVER (PARTITION BY p.player_id ORDER BY t.year) AS rn
                FROM PLAYERS p
                JOIN SQUADS s ON p.player_id = s.player_id
                JOIN TOURNAMENT_STANDINGS ts ON s.tournament_id = ts.tournament_id AND s.team_id = ts.team_id
                JOIN TOURNAMENTS t ON ts.tournament_id = t.tournament_id
                WHERE ts.position <= %s
            ),
            PlayerStreaks AS (
                SELECT player_id, given_name, family_name, year,
                    year - (rn * 4) AS streak_group
                FROM PlayerTournamentYears
            ),
            PlayerConsecutive AS (
                SELECT player_id, given_name, family_name,
                    MIN(year) AS start_year, MAX(year) AS end_year,
                    COUNT(*) AS consecutive_count
                FROM PlayerStreaks
                GROUP BY player_id, given_name, family_name, streak_group
                HAVING COUNT(*) >= 2
            )
            SELECT
                player_id AS [Player ID], given_name AS [Given Name],
                family_name AS [Family Name], start_year AS [Start Year],
                end_year AS [End Year], consecutive_count AS [Consecutive]
            FROM PlayerConsecutive
            ORDER BY consecutive_count DESC, start_year
        """,
        'params': [{'name': 'standing', 'prompt': 'Enter standing threshold (1=winner, 2=finalist, 3=semi, 4=quarter): ', 'type': 'int'}],
        'sort_info': 'Consecutive Count (descending)'
    },
    
    '3b': {
        'name': 'Teams with Most Consecutive Top Finishes',
        'description': 'Teams with most consecutive WCs finishing at standing <= N',
        'query': """
            WITH TeamTournamentYears AS (
                SELECT t.team_id, t.team_name, tn.year,
                    ROW_NUMBER() OVER (PARTITION BY t.team_id ORDER BY tn.year) AS rn
                FROM TEAMS t
                JOIN TOURNAMENT_STANDINGS ts ON t.team_id = ts.team_id
                JOIN TOURNAMENTS tn ON ts.tournament_id = tn.tournament_id
                WHERE ts.position <= %s
            ),
            TeamStreaks AS (
                SELECT team_id, team_name, year, year - (rn * 4) AS streak_group
                FROM TeamTournamentYears
            ),
            TeamConsecutive AS (
                SELECT team_id, team_name, MIN(year) AS start_year,
                    MAX(year) AS end_year, COUNT(*) AS consecutive_count
                FROM TeamStreaks
                GROUP BY team_id, team_name, streak_group
                HAVING COUNT(*) >= 2
            )
            SELECT
                team_id AS [Team ID], team_name AS [Team Name],
                start_year AS [Start Year], end_year AS [End Year],
                consecutive_count AS [Consecutive]
            FROM TeamConsecutive
            ORDER BY consecutive_count DESC, start_year
        """,
        'params': [{'name': 'standing', 'prompt': 'Enter standing threshold (1=winner, 2=finalist, 3=semi, 4=quarter): ', 'type': 'int'}],
        'sort_info': 'Consecutive Count (descending)'
    },
    
    '3c': {
        'name': 'Managers with Most Consecutive Top Finishes',
        'description': 'Managers with most consecutive WCs finishing at standing <= N',
        'query': """
            WITH ManagerTournamentYears AS (
                SELECT DISTINCT m.manager_id, m.given_name, m.family_name, t.year
                FROM MANAGERS m
                JOIN MANAGER_APPEARANCES ma ON m.manager_id = ma.manager_id
                JOIN MATCHES mt ON ma.match_id = mt.match_id
                JOIN TOURNAMENT_STANDINGS ts ON mt.tournament_id = ts.tournament_id AND ma.team_id = ts.team_id
                JOIN TOURNAMENTS t ON mt.tournament_id = t.tournament_id
                WHERE ts.position <= %s
            ),
            ManagerYearsRanked AS (
                SELECT manager_id, given_name, family_name, year,
                    ROW_NUMBER() OVER (PARTITION BY manager_id ORDER BY year) AS rn
                FROM ManagerTournamentYears
            ),
            ManagerStreaks AS (
                SELECT manager_id, given_name, family_name, year,
                    year - (rn * 4) AS streak_group
                FROM ManagerYearsRanked
            ),
            ManagerConsecutive AS (
                SELECT manager_id, given_name, family_name,
                    MIN(year) AS start_year, MAX(year) AS end_year,
                    COUNT(*) AS consecutive_count
                FROM ManagerStreaks
                GROUP BY manager_id, given_name, family_name, streak_group
                HAVING COUNT(*) >= 2
            )
            SELECT
                manager_id AS [Manager ID], given_name AS [Given Name],
                family_name AS [Family Name], start_year AS [Start Year],
                end_year AS [End Year], consecutive_count AS [Consecutive]
            FROM ManagerConsecutive
            ORDER BY consecutive_count DESC, start_year
        """,
        'params': [{'name': 'standing', 'prompt': 'Enter standing threshold (1=winner, 2=finalist, 3=semi, 4=quarter): ', 'type': 'int'}],
        'sort_info': 'Consecutive Count (descending)'
    },
    
    # =========================================================================
    # QUERY 4: Player/Team/Manager with best win rate
    # =========================================================================
    '4a': {
        'name': 'Players with Best Win Rate',
        'description': 'Players ranked by match win percentage (min 5 matches)',
        'query': """
            WITH PlayerMatches AS (
                SELECT p.player_id, p.given_name, p.family_name, pa.match_id,
                    CASE WHEN (m.home_team_id = s.team_id AND m.home_team_score > m.away_team_score) OR
                         (m.away_team_id = s.team_id AND m.away_team_score > m.home_team_score) THEN 1 ELSE 0 END AS win
                FROM PLAYERS p
                JOIN PLAYER_APPEARANCES pa ON p.player_id = pa.player_id
                JOIN MATCHES m ON pa.match_id = m.match_id
                JOIN SQUADS s ON p.player_id = s.player_id AND m.tournament_id = s.tournament_id
                WHERE s.team_id IN (m.home_team_id, m.away_team_id)
            )
            SELECT player_id AS [Player ID], given_name AS [Given Name],
                family_name AS [Family Name], COUNT(*) AS [Matches], SUM(win) AS [Wins],
                CAST(SUM(win) AS FLOAT) / COUNT(*) * 100 AS [Win Rate %]
            FROM PlayerMatches
            GROUP BY player_id, given_name, family_name
            HAVING COUNT(*) >= 5
            ORDER BY CAST(SUM(win) AS FLOAT) / COUNT(*) * 100 DESC
        """,
        'sort_info': 'Win Rate (descending)'
    },
    
    '4b': {
        'name': 'Teams with Best Win Rate',
        'description': 'Teams ranked by match win percentage (min 10 matches)',
        'query': """
            WITH TeamMatches AS (
                SELECT t.team_id, t.team_name, m.match_id,
                    CASE WHEN (m.home_team_id = t.team_id AND m.home_team_score > m.away_team_score) OR
                         (m.away_team_id = t.team_id AND m.away_team_score > m.home_team_score) THEN 1 ELSE 0 END AS win
                FROM TEAMS t
                JOIN MATCHES m ON t.team_id IN (m.home_team_id, m.away_team_id)
            )
            SELECT team_id AS [Team ID], team_name AS [Team Name],
                COUNT(*) AS [Matches], SUM(win) AS [Wins],
                CAST(SUM(win) AS FLOAT) / COUNT(*) * 100 AS [Win Rate %]
            FROM TeamMatches
            GROUP BY team_id, team_name
            HAVING COUNT(*) >= 10
            ORDER BY CAST(SUM(win) AS FLOAT) / COUNT(*) * 100 DESC
        """,
        'sort_info': 'Win Rate (descending)'
    },
    
    '4c': {
        'name': 'Managers with Best Win Rate',
        'description': 'Managers ranked by match win percentage (min 5 matches)',
        'query': """
            WITH ManagerMatches AS (
                SELECT m.manager_id, m.given_name, m.family_name, ma.match_id,
                    CASE WHEN (mt.home_team_id = ma.team_id AND mt.home_team_score > mt.away_team_score) OR
                         (mt.away_team_id = ma.team_id AND mt.away_team_score > mt.home_team_score) THEN 1 ELSE 0 END AS win
                FROM MANAGERS m
                JOIN MANAGER_APPEARANCES ma ON m.manager_id = ma.manager_id
                JOIN MATCHES mt ON ma.match_id = mt.match_id
            )
            SELECT manager_id AS [Manager ID], given_name AS [Given Name],
                family_name AS [Family Name], COUNT(*) AS [Matches], SUM(win) AS [Wins],
                CAST(SUM(win) AS FLOAT) / COUNT(*) * 100 AS [Win Rate %]
            FROM ManagerMatches
            GROUP BY manager_id, given_name, family_name
            HAVING COUNT(*) >= 5
            ORDER BY CAST(SUM(win) AS FLOAT) / COUNT(*) * 100 DESC
        """,
        'sort_info': 'Win Rate (descending)'
    },
    
    # =========================================================================
    # QUERY 5: Matches between recent top teams
    # =========================================================================
    '5': {
        'name': 'Matches Between Recent Top Teams',
        'description': 'Matches where both teams had top-4 finish in their 2 most recent WCs',
        'query': """
            WITH TeamRecentStandings AS (
                SELECT ts.team_id, ts.tournament_id, t.year, ts.position,
                    ROW_NUMBER() OVER (PARTITION BY ts.team_id ORDER BY t.year DESC) AS recency_rank
                FROM TOURNAMENT_STANDINGS ts
                JOIN TOURNAMENTS t ON ts.tournament_id = t.tournament_id
                WHERE ts.position <= 4
            ),
            TeamsWithTwoRecentTop4 AS (
                SELECT team_id FROM TeamRecentStandings
                WHERE recency_rank <= 2
                GROUP BY team_id HAVING COUNT(*) = 2
            )
            SELECT m.match_id AS [Match ID], m.match_name AS [Match],
                t.tournament_name AS [Tournament], ht.team_name AS [Home Team],
                at.team_name AS [Away Team], m.home_team_score AS [Home Score],
                m.away_team_score AS [Away Score], m.stage_name AS [Stage]
            FROM MATCHES m
            JOIN TOURNAMENTS t ON m.tournament_id = t.tournament_id
            JOIN TEAMS ht ON m.home_team_id = ht.team_id
            JOIN TEAMS at ON m.away_team_id = at.team_id
            WHERE m.home_team_id IN (SELECT team_id FROM TeamsWithTwoRecentTop4)
              AND m.away_team_id IN (SELECT team_id FROM TeamsWithTwoRecentTop4)
            ORDER BY t.year DESC, m.match_date
        """,
        'sort_info': 'Year (descending), Match Date'
    },
    
    # =========================================================================
    # QUERY 6: Strongest squad
    # =========================================================================
    '6': {
        'name': 'Strongest Squads by Prior Goals',
        'description': 'Squads with most total goals scored by players in prior tournaments',
        'query': """
            WITH PlayerGoalsPriorToTournament AS (
                SELECT s.tournament_id, s.team_id, s.player_id,
                    (SELECT COUNT(*) FROM GOALS g
                     JOIN MATCHES m ON g.match_id = m.match_id
                     JOIN TOURNAMENTS t_goal ON m.tournament_id = t_goal.tournament_id
                     JOIN TOURNAMENTS t_squad ON s.tournament_id = t_squad.tournament_id
                     WHERE g.player_id = s.player_id AND t_goal.year < t_squad.year AND g.own_goal = 0
                    ) AS prior_goals
                FROM SQUADS s
            ),
            SquadTotalPriorGoals AS (
                SELECT tournament_id, team_id, SUM(prior_goals) AS total_prior_goals
                FROM PlayerGoalsPriorToTournament
                GROUP BY tournament_id, team_id
            )
            SELECT t.tournament_name AS [Tournament], tm.team_name AS [Team],
                stpg.total_prior_goals AS [Prior Goals]
            FROM SquadTotalPriorGoals stpg
            JOIN TOURNAMENTS t ON stpg.tournament_id = t.tournament_id
            JOIN TEAMS tm ON stpg.team_id = tm.team_id
            ORDER BY stpg.total_prior_goals DESC
        """,
        'sort_info': 'Prior Goals (descending)'
    },
    
    # =========================================================================
    # QUERY 7: Stadium home win rate
    # =========================================================================
    '7': {
        'name': 'Stadium Home Win Rate',
        'description': 'Top stadiums by home team win rate (min 5 matches)',
        'query': """
            WITH StadiumHomeResults AS (
                SELECT s.stadium_id, s.stadium_name, m.match_id,
                    CASE WHEN m.home_team_score > m.away_team_score THEN 1 ELSE 0 END AS home_win
                FROM STADIUMS s
                JOIN MATCHES m ON s.stadium_id = m.stadium_id
            )
            SELECT stadium_id AS [Stadium ID], stadium_name AS [Stadium],
                COUNT(*) AS [Matches], SUM(home_win) AS [Home Wins],
                CAST(SUM(home_win) AS FLOAT) / COUNT(*) * 100 AS [Home Win Rate %]
            FROM StadiumHomeResults
            GROUP BY stadium_id, stadium_name
            HAVING COUNT(*) >= 5
            ORDER BY CAST(SUM(home_win) AS FLOAT) / COUNT(*) * 100 DESC
        """,
        'sort_info': 'Home Win Rate (descending)'
    },
    
    # =========================================================================
    # QUERY 8: Tournaments with all awards to champions
    # =========================================================================
    '8': {
        'name': 'Tournaments with All Awards to Champions',
        'description': 'Tournaments where every award went to a player from the winning team',
        'query': """
            SELECT t.tournament_id AS [Tournament ID], t.tournament_name AS [Tournament],
                t.year AS [Year], tm.team_name AS [Champion]
            FROM TOURNAMENTS t
            JOIN TEAMS tm ON t.winner_team_id = tm.team_id
            WHERE NOT EXISTS (
                SELECT 1 FROM AWARD_WINNERS aw
                JOIN SQUADS s ON aw.player_id = s.player_id AND aw.tournament_id = s.tournament_id
                WHERE aw.tournament_id = t.tournament_id AND s.team_id <> t.winner_team_id
            )
            AND EXISTS (SELECT 1 FROM AWARD_WINNERS aw WHERE aw.tournament_id = t.tournament_id)
            ORDER BY t.year
        """,
        'sort_info': 'Year (ascending)'
    },
    
    # =========================================================================
    # QUERY 9: Referees by knockout stage matches
    # =========================================================================
    '9': {
        'name': 'Referees by Knockout Stage Matches',
        'description': 'Top referees by matches officiated at or above given stage level',
        'query': """
            SELECT r.referee_id AS [Referee ID], r.given_name AS [Given Name],
                r.family_name AS [Family Name], COUNT(*) AS [Matches]
            FROM REFEREES r
            JOIN MATCHES m ON r.referee_id = m.referee_id
            JOIN STAGE_HIERARCHY sh ON m.stage_name = sh.stage_name
            WHERE sh.stage_level >= %s
            GROUP BY r.referee_id, r.given_name, r.family_name
            ORDER BY COUNT(*) DESC
        """,
        'params': [{'name': 'min_stage', 'prompt': 'Enter min stage level (1=Group, 3=R16, 4=QF, 5=SF, 6=3rd, 7=Final): ', 'type': 'int'}],
        'sort_info': 'Matches (descending)'
    },
    
    # =========================================================================
    # QUERY 10: Referees with most card points
    # =========================================================================
    '10': {
        'name': 'Referees with Most Card Points Given',
        'description': 'Top referees by card points given (red=1, yellow=0.5)',
        'query': """
            WITH RefereeCards AS (
                SELECT r.referee_id, r.given_name, r.family_name,
                    SUM(CASE WHEN b.second_yellow_card = 1 THEN 1.0
                             WHEN b.red_card = 1 THEN 1.0
                             WHEN b.yellow_card = 1 THEN 0.5 ELSE 0 END) AS card_points
                FROM REFEREES r
                JOIN MATCHES m ON r.referee_id = m.referee_id
                JOIN BOOKINGS b ON m.match_id = b.match_id
                GROUP BY r.referee_id, r.given_name, r.family_name
            )
            SELECT referee_id AS [Referee ID], given_name AS [Given Name],
                family_name AS [Family Name], card_points AS [Card Points]
            FROM RefereeCards
            ORDER BY card_points DESC
        """,
        'sort_info': 'Card Points (descending)'
    },
    
    # =========================================================================
    # QUERY 11: Teams with best penalty shootout win rate
    # =========================================================================
    '11': {
        'name': 'Teams with Best Penalty Shootout Record',
        'description': 'Top teams by shootout win rate (min 3 shootouts)',
        'query': """
            WITH TeamShootouts AS (
                SELECT t.team_id, t.team_name, m.match_id,
                    CASE WHEN m.home_team_id = t.team_id AND m.home_team_score_penalties > m.away_team_score_penalties THEN 1
                         WHEN m.away_team_id = t.team_id AND m.away_team_score_penalties > m.home_team_score_penalties THEN 1
                         ELSE 0 END AS shootout_win
                FROM TEAMS t
                JOIN MATCHES m ON t.team_id IN (m.home_team_id, m.away_team_id)
                WHERE m.penalty_shootout = 1
            )
            SELECT team_id AS [Team ID], team_name AS [Team Name],
                COUNT(*) AS [Shootouts], SUM(shootout_win) AS [Wins],
                CAST(SUM(shootout_win) AS FLOAT) / COUNT(*) * 100 AS [Win Rate %]
            FROM TeamShootouts
            GROUP BY team_id, team_name
            HAVING COUNT(*) >= 3
            ORDER BY CAST(SUM(shootout_win) AS FLOAT) / COUNT(*) * 100 DESC
        """,
        'sort_info': 'Win Rate (descending)'
    },
    
    # =========================================================================
    # QUERY 12: Best comeback matches
    # =========================================================================
    '12': {
        'name': 'Best Comeback Matches',
        'description': 'Matches where the winner overcame a 2+ goal deficit',
        'query': """
            WITH GoalEvents AS (
                SELECT g.match_id, g.minute_regulation, g.minute_stoppage, m.home_team_id, m.away_team_id,
                    CASE WHEN EXISTS (SELECT 1 FROM SQUADS s WHERE s.player_id = g.player_id 
                              AND s.tournament_id = m.tournament_id AND s.team_id = m.home_team_id) AND g.own_goal = 0 THEN 1
                         WHEN EXISTS (SELECT 1 FROM SQUADS s WHERE s.player_id = g.player_id 
                              AND s.tournament_id = m.tournament_id AND s.team_id = m.away_team_id) AND g.own_goal = 1 THEN 1
                         ELSE 0 END AS home_goal,
                    CASE WHEN EXISTS (SELECT 1 FROM SQUADS s WHERE s.player_id = g.player_id 
                              AND s.tournament_id = m.tournament_id AND s.team_id = m.away_team_id) AND g.own_goal = 0 THEN 1
                         WHEN EXISTS (SELECT 1 FROM SQUADS s WHERE s.player_id = g.player_id 
                              AND s.tournament_id = m.tournament_id AND s.team_id = m.home_team_id) AND g.own_goal = 1 THEN 1
                         ELSE 0 END AS away_goal
                FROM GOALS g JOIN MATCHES m ON g.match_id = m.match_id
            ),
            RunningScore AS (
                SELECT match_id, home_team_id, away_team_id, minute_regulation,
                    SUM(home_goal) OVER (PARTITION BY match_id ORDER BY minute_regulation, minute_stoppage ROWS UNBOUNDED PRECEDING) AS home_running,
                    SUM(away_goal) OVER (PARTITION BY match_id ORDER BY minute_regulation, minute_stoppage ROWS UNBOUNDED PRECEDING) AS away_running
                FROM GoalEvents
            ),
            MaxDeficits AS (
                SELECT match_id, home_team_id, away_team_id,
                    MAX(away_running - home_running) AS max_home_deficit,
                    MAX(home_running - away_running) AS max_away_deficit
                FROM RunningScore GROUP BY match_id, home_team_id, away_team_id
            ),
            Comebacks AS (
                SELECT md.match_id, m.match_name, t.tournament_name, ht.team_name AS home_team,
                    at.team_name AS away_team, m.home_team_score, m.away_team_score,
                    CASE WHEN m.home_team_score > m.away_team_score THEN md.max_home_deficit
                         WHEN m.away_team_score > m.home_team_score THEN md.max_away_deficit ELSE 0 END AS deficit_overcome
                FROM MaxDeficits md
                JOIN MATCHES m ON md.match_id = m.match_id
                JOIN TOURNAMENTS t ON m.tournament_id = t.tournament_id
                JOIN TEAMS ht ON m.home_team_id = ht.team_id
                JOIN TEAMS at ON m.away_team_id = at.team_id
                WHERE (m.home_team_score > m.away_team_score AND md.max_home_deficit >= 2)
                   OR (m.away_team_score > m.home_team_score AND md.max_away_deficit >= 2)
            )
            SELECT match_id AS [Match ID], match_name AS [Match], tournament_name AS [Tournament],
                home_team AS [Home Team], away_team AS [Away Team], home_team_score AS [Home Score],
                away_team_score AS [Away Score], deficit_overcome AS [Deficit Overcome]
            FROM Comebacks ORDER BY deficit_overcome DESC
        """,
        'sort_info': 'Deficit Overcome (descending)'
    },
    
    # =========================================================================
    # QUERY 13: Tournaments with most stoppage time goals
    # =========================================================================
    '13': {
        'name': 'Tournaments with Most Stoppage Time Goals',
        'description': 'Top tournaments by goals scored in stoppage time',
        'query': """
            SELECT t.tournament_id AS [Tournament ID], t.tournament_name AS [Tournament],
                t.year AS [Year], COUNT(*) AS [Stoppage Time Goals]
            FROM GOALS g
            JOIN MATCHES m ON g.match_id = m.match_id
            JOIN TOURNAMENTS t ON m.tournament_id = t.tournament_id
            WHERE g.minute_stoppage > 0
            GROUP BY t.tournament_id, t.tournament_name, t.year
            ORDER BY COUNT(*) DESC
        """,
        'sort_info': 'Stoppage Time Goals (descending)'
    },
    
    # =========================================================================
    # QUERY 14: Positions with most goals
    # =========================================================================
    '14': {
        'name': 'Positions with Most Goals',
        'description': 'Top positions by total goals scored across all WCs',
        'query': """
            SELECT pp.position_code AS [Position Code], pp.position_name AS [Position],
                COUNT(*) AS [Total Goals]
            FROM GOALS g
            JOIN PLAYER_APPEARANCES pa ON g.match_id = pa.match_id AND g.player_id = pa.player_id
            JOIN PLAYER_POSITIONS pp ON pa.position_code = pp.position_code
            WHERE g.own_goal = 0
            GROUP BY pp.position_code, pp.position_name
            ORDER BY COUNT(*) DESC
        """,
        'sort_info': 'Total Goals (descending)'
    },
    
    # =========================================================================
    # QUERY 15: Shirt numbers with most goals
    # =========================================================================
    '15': {
        'name': 'Shirt Numbers with Most Goals',
        'description': 'Top shirt numbers by total goals across all WCs',
        'query': """
            SELECT s.shirt_number AS [Shirt Number], COUNT(*) AS [Total Goals]
            FROM GOALS g
            JOIN MATCHES m ON g.match_id = m.match_id
            JOIN SQUADS s ON g.player_id = s.player_id AND m.tournament_id = s.tournament_id
            WHERE g.own_goal = 0
            GROUP BY s.shirt_number
            ORDER BY COUNT(*) DESC
        """,
        'sort_info': 'Total Goals (descending)'
    },
    
    # =========================================================================
    # QUERY 16: Golden generation players
    # =========================================================================
    '16': {
        'name': 'Golden Generation Players',
        'description': 'Players with most consecutive tournament appearances for a country',
        'query': """
            WITH PlayerTournaments AS (
                SELECT p.player_id, p.given_name, p.family_name, t.year,
                    ROW_NUMBER() OVER (PARTITION BY p.player_id ORDER BY t.year) AS rn
                FROM PLAYERS p
                JOIN SQUADS s ON p.player_id = s.player_id
                JOIN TEAMS tm ON s.team_id = tm.team_id
                JOIN TOURNAMENTS t ON s.tournament_id = t.tournament_id
                WHERE tm.team_name = %s
            ),
            PlayerStreaks AS (
                SELECT player_id, given_name, family_name, year, year - (rn * 4) AS streak_group
                FROM PlayerTournaments
            ),
            PlayerConsecutive AS (
                SELECT player_id, given_name, family_name, MIN(year) AS start_year,
                    MAX(year) AS end_year, COUNT(*) AS consecutive_tournaments
                FROM PlayerStreaks
                GROUP BY player_id, given_name, family_name, streak_group
            )
            SELECT player_id AS [Player ID], given_name AS [Given Name],
                family_name AS [Family Name], start_year AS [Start Year],
                end_year AS [End Year], consecutive_tournaments AS [Consecutive WCs]
            FROM PlayerConsecutive
            ORDER BY consecutive_tournaments DESC, start_year
        """,
        'params': [{'name': 'country', 'prompt': 'Enter country name (e.g., Brazil, Germany): ', 'type': 'str'}],
        'sort_info': 'Consecutive Tournaments (descending)'
    },
    
    # =========================================================================
    # QUERY 17: Confederation with most qualified teams
    # =========================================================================
    '17': {
        'name': 'Confederations by Qualified Teams',
        'description': 'Top confederations by total qualifications across all tournaments',
        'query': """
            SELECT c.confederation_id AS [Confederation ID], c.confederation_name AS [Confederation],
                c.confederation_code AS [Code], COUNT(*) AS [Total Qualifications]
            FROM CONFEDERATIONS c
            JOIN TEAMS t ON c.confederation_id = t.confederation_id
            JOIN QUALIFIED_TEAMS qt ON t.team_id = qt.team_id
            GROUP BY c.confederation_id, c.confederation_name, c.confederation_code
            ORDER BY COUNT(*) DESC
        """,
        'sort_info': 'Total Qualifications (descending)'
    },
    
    # =========================================================================
    # QUERY 18: Awards to non-champion players
    # =========================================================================
    '18': {
        'name': 'Awards to Non-Champion Players',
        'description': 'Tournaments with most awards won by non-winning teams',
        'query': """
            WITH NonChampionAwards AS (
                SELECT aw.tournament_id, COUNT(*) AS non_champion_awards
                FROM AWARD_WINNERS aw
                JOIN SQUADS s ON aw.player_id = s.player_id AND aw.tournament_id = s.tournament_id
                JOIN TOURNAMENTS t ON aw.tournament_id = t.tournament_id
                WHERE s.team_id <> t.winner_team_id
                GROUP BY aw.tournament_id
            )
            SELECT t.tournament_id AS [Tournament ID], t.tournament_name AS [Tournament],
                t.year AS [Year], nca.non_champion_awards AS [Non-Champion Awards]
            FROM NonChampionAwards nca
            JOIN TOURNAMENTS t ON nca.tournament_id = t.tournament_id
            ORDER BY nca.non_champion_awards DESC
        """,
        'sort_info': 'Non-Champion Awards (descending)'
    },
    
    # =========================================================================
    # QUERY 19: Squad with most substitutions
    # =========================================================================
    '19': {
        'name': 'Squads with Most Substitutions',
        'description': 'Squads with the most substitutions made',
        'query': """
            WITH SquadSubstitutions AS (
                SELECT m.tournament_id, s.team_id, COUNT(*) AS substitution_count
                FROM SUBSTITUTIONS sub
                JOIN MATCHES m ON sub.match_id = m.match_id
                JOIN SQUADS s ON sub.player_id = s.player_id AND m.tournament_id = s.tournament_id
                WHERE sub.coming_on = 1
                GROUP BY m.tournament_id, s.team_id
            )
            SELECT t.tournament_name AS [Tournament], tm.team_name AS [Team],
                ss.substitution_count AS [Substitutions]
            FROM SquadSubstitutions ss
            JOIN TOURNAMENTS t ON ss.tournament_id = t.tournament_id
            JOIN TEAMS tm ON ss.team_id = tm.team_id
            ORDER BY ss.substitution_count DESC
        """,
        'sort_info': 'Substitutions (descending)'
    },
    
    # =========================================================================
    # QUERY 20: Substitute scorers
    # =========================================================================
    '20': {
        'name': 'Substitute Scorers',
        'description': 'Players who scored after being substituted in, with time elapsed',
        'query': """
            SELECT m.match_id AS [Match ID], t.tournament_name AS [Tournament],
                p.player_id AS [Player ID], p.given_name AS [Given Name], p.family_name AS [Family Name],
                sub.minute_regulation AS [Sub Minute], g.minute_regulation AS [Goal Minute],
                g.minute_regulation - sub.minute_regulation AS [Mins After Sub]
            FROM GOALS g
            JOIN SUBSTITUTIONS sub ON g.match_id = sub.match_id AND g.player_id = sub.player_id
            JOIN MATCHES m ON g.match_id = m.match_id
            JOIN TOURNAMENTS t ON m.tournament_id = t.tournament_id
            JOIN PLAYERS p ON g.player_id = p.player_id
            WHERE sub.coming_on = 1 AND g.minute_regulation > sub.minute_regulation AND g.own_goal = 0
            ORDER BY g.minute_regulation - sub.minute_regulation ASC
        """,
        'sort_info': 'Minutes After Substitution (ascending)'
    },
    
    # =========================================================================
    # QUERY 21: Host advantage by stage
    # =========================================================================
    '21': {
        'name': 'Host Advantage by Stage',
        'description': 'Host countries that reached a higher stage when hosting vs non-host',
        'query': """
            WITH HostPerformance AS (
                SELECT t.tournament_id, t.host_team_id, qt.performance AS host_stage, sh.stage_level AS host_stage_level
                FROM TOURNAMENTS t
                JOIN QUALIFIED_TEAMS qt ON t.tournament_id = qt.tournament_id AND t.host_team_id = qt.team_id
                JOIN STAGE_HIERARCHY sh ON qt.performance = sh.stage_name
            ),
            NonHostBestPerformance AS (
                SELECT qt.team_id, MAX(sh.stage_level) AS best_non_host_level
                FROM QUALIFIED_TEAMS qt
                JOIN TOURNAMENTS t ON qt.tournament_id = t.tournament_id
                JOIN STAGE_HIERARCHY sh ON qt.performance = sh.stage_name
                WHERE qt.team_id <> t.host_team_id
                GROUP BY qt.team_id
            )
            SELECT hp.tournament_id AS [Tournament ID], t.tournament_name AS [Tournament],
                t.year AS [Year], tm.team_name AS [Host Team], hp.host_stage AS [Host Stage],
                hp.host_stage_level AS [Host Level], nhbp.best_non_host_level AS [Best Non-Host Level]
            FROM HostPerformance hp
            JOIN TOURNAMENTS t ON hp.tournament_id = t.tournament_id
            JOIN TEAMS tm ON hp.host_team_id = tm.team_id
            LEFT JOIN NonHostBestPerformance nhbp ON hp.host_team_id = nhbp.team_id
            WHERE hp.host_stage_level > ISNULL(nhbp.best_non_host_level, 0)
            ORDER BY t.year
        """,
        'sort_info': 'Year (ascending)'
    },
}


class QueryManager:
    """Manages query execution and parameter handling."""
    
    def __init__(self, db):
        self.db = db
    
    def get_query_list(self) -> List[Tuple[str, str, str]]:
        """Get list of (key, name, description) for all queries."""
        result = []
        def sort_key(k):
            num = ''
            suffix = ''
            for i, c in enumerate(k):
                if c.isdigit():
                    num += c
                else:
                    suffix = k[i:]
                    break
            return (int(num) if num else 0, suffix)
        
        for key in sorted(PREDEFINED_QUERIES.keys(), key=sort_key):
            q = PREDEFINED_QUERIES[key]
            result.append((key, q['name'], q['description']))
        return result
    
    def get_query(self, key: str) -> Optional[Dict]:
        return PREDEFINED_QUERIES.get(key)
    
    def query_requires_params(self, key: str) -> bool:
        q = self.get_query(key)
        return q is not None and 'params' in q and len(q['params']) > 0
    
    def validate_param(self, value: str, param_def: Dict) -> Tuple[bool, Any, str]:
        """Validate and convert a parameter value."""
        param_type = param_def.get('type', 'str')
        
        if not value.strip():
            return False, None, "This field is required"
        
        value = value.strip()
        
        if param_type == 'int':
            try:
                return True, int(value), ""
            except ValueError:
                return False, None, "Must be a valid integer"
        
        elif param_type == 'year':
            try:
                year = int(value)
                if year < 1930 or year > 2030:
                    return False, None, "Year must be between 1930 and 2030"
                return True, year, ""
            except ValueError:
                return False, None, "Must be a valid year"
        
        else:  # str - prevent SQL injection
            dangerous = ['"', "'", ';', '--', '/*', '*/', 'DROP', 'DELETE', 'INSERT', 'UPDATE', 'TRUNCATE', 'ALTER', 'EXEC', 'OR', 'AND']
            if any(d.upper() in value.upper() for d in dangerous):
                return False, None, "Invalid characters in input"
            return True, value, ""
    
    def execute_query(self, key: str, params: Dict = None) -> Tuple[List[Tuple], List[str], str]:
        """Execute a predefined query with optional parameters."""
        query_def = self.get_query(key)
        if not query_def:
            raise ValueError(f"Unknown query: {key}")
        
        sql = query_def['query']
        sort_info = query_def.get('sort_info', '')
        
        param_tuple = None
        if params and 'params' in query_def:
            param_values = []
            for p in query_def['params']:
                param_values.append(params.get(p['name']))
            param_tuple = tuple(param_values)
        
        rows, columns = self.db.execute_query(sql, param_tuple)
        return rows, columns, sort_info