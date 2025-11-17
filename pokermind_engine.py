import itertools
from collections import Counter

# --- CLASE 1: PlayerData ---
class PlayerData:
    def __init__(self, name, bet_frequency=None, bet_size=None, fold_probability=None, decision_speed=None, position=None):
        self.name = name; self.bet_frequency = bet_frequency; self.bet_size = bet_size; self.fold_probability = fold_probability; self.decision_speed = decision_speed; self.position = position

# --- CLASE 2: GameState ---
class GameState:
    def __init__(self, hole_cards, community_cards, num_players, betting_round, opponents=None):
        self.hole_cards = hole_cards; self.community_cards = community_cards; self.num_players = num_players; self.betting_round = betting_round; self.opponents = opponents or []

# --- CLASE 3: ProbabilisticCalculator ---
class ProbabilisticCalculator:
    def __init__(self, game_state):
        self.game_state = game_state
        self.all_cards = self.game_state.hole_cards + self.game_state.community_cards
        self.deck = self._initialize_deck(self.all_cards)
        self.hand_strength_map = {
            0: "Carta Alta", 1: "Un Par", 2: "Dos Pares", 3: "Trío",
            4: "Escalera", 5: "Color", 6: "Full House", 7: "Póker", 8: "Escalera de Color"
        }

    def _initialize_deck(self, excluded_cards):
        suits = ['h', 'd', 'c', 's']; ranks = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
        deck = [r + s for r in ranks for s in suits]
        normalized_excluded = []
        for card in excluded_cards:
            if len(card) == 2:
                normalized_excluded.append(card)
        for card in normalized_excluded:
            if card in deck: deck.remove(card)
        return deck

    def get_best_5_card_hand_strength(self, available_cards):
        if len(available_cards) < 5: return 0
        best_strength = 0
        for hand_combination in itertools.combinations(available_cards, 5):
            strength = self._calculate_5_card_strength(list(hand_combination))
            if strength > best_strength: best_strength = strength
        return best_strength

    def _calculate_5_card_strength(self, cards):
        ranks = [c[:-1] for c in cards]; suits = [c[-1] for c in cards]
        rank_counts = Counter(ranks); suit_counts = Counter(suits)
        is_flush = any(count >= 5 for count in suit_counts.values())
        is_four_of_a_kind = any(count == 4 for count in rank_counts.values())
        is_three_of_a_kind = any(count == 3 for count in rank_counts.values())
        pairs = sum(1 for count in rank_counts.values() if count == 2)
        is_straight = False
        unique_values = sorted(list(set([self._rank_to_value(r) for r in ranks])))
        if len(unique_values) >= 5:
            for i in range(len(unique_values) - 4):
                if unique_values[i+4] - unique_values[i] == 4: is_straight = True; break
        if set([14, 2, 3, 4, 5]).issubset(set(unique_values)): is_straight = True
        if is_straight and is_flush: return 8
        if is_four_of_a_kind: return 7
        if is_three_of_a_kind and pairs >= 1: return 6
        if is_flush: return 5
        if is_straight: return 4
        if is_three_of_a_kind: return 3
        if pairs >= 2: return 2
        if pairs == 1: return 1
        return 0

    def _rank_to_value(self, rank):
        rank_map = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, 'T': 10, '10': 10, 'J': 11, 'Q': 12, 'D': 12, 'K': 13, 'R': 13, 'A': 14}
        return rank_map.get(rank, 0)

    def calculate_outs(self, current_strength):
        outs = 0
        remaining_cards_to_deal = 5 - len(self.game_state.community_cards)
        if remaining_cards_to_deal == 0: return 0
        suits = [c[-1] for c in self.all_cards]
        suit_counts = Counter(suits)
        for suit, count in suit_counts.items():
            if count == 4:
                outs += 9
                break
        if current_strength >= 3: return 0
        return outs

    def calculate_odds(self, outs):
        unknown_cards = len(self.deck)
        if outs == 0 or unknown_cards == 0: return float('inf')
        return (unknown_cards - outs) / outs

    def calculate_equity(self, outs):
        unknown_cards = len(self.deck)
        if unknown_cards == 0: return 0.0
        if len(self.game_state.community_cards) == 3: return min((outs * 4), 100.0)
        elif len(self.game_state.community_cards) == 4: return min((outs * 2), 100.0)
        else: return 0.0

    def _map_strength_to_rank(self, strength_name):
        mapping = {
            "Escalera de Color": 0.95, "Póker": 0.9, "Full House": 0.85,
            "Color": 0.75, "Escalera": 0.7, 
            "Trío": 0.5, "Dos Pares": 0.4,
            "Un Par": 0.3, "Carta Alta": 0.1, "Desconocida": 0.0
        }
        return mapping.get(strength_name, 0.0)

    def _calculate_fuzzy_values(self, rank_x):
        mu_debil = 0.0
        if rank_x <= 0.2: mu_debil = 1.0
        elif rank_x < 0.4: mu_debil = (0.4 - rank_x) / 0.2
        mu_media = 0.0
        if 0.2 < rank_x <= 0.4: mu_media = (rank_x - 0.2) / 0.2
        elif 0.4 < rank_x <= 0.6: mu_media = 1.0
        elif 0.6 < rank_x < 0.8: mu_media = (0.8 - rank_x) / 0.2
        mu_fuerte = 0.0
        if 0.6 <= rank_x < 0.8: mu_fuerte = (rank_x - 0.6) / 0.2
        elif rank_x >= 0.8: mu_fuerte = 1.0
        return {"mu_fuerte": round(mu_fuerte, 2), "mu_media": round(mu_media, 2), "mu_debil": round(mu_debil, 2)}

    def get_probabilities(self):
        current_strength_score = self.get_best_5_card_hand_strength(self.all_cards)
        current_strength_name = self.hand_strength_map.get(current_strength_score, "Desconocida")
        rank_relativo = self._map_strength_to_rank(current_strength_name)
        fuzzy_values = self._calculate_fuzzy_values(rank_relativo)
        if current_strength_score >= 4:
            outs = 0
        else:
            outs = self.calculate_outs(current_strength_score)
        odds = self.calculate_odds(outs)
        equity = self.calculate_equity(outs)
        return {"current_strength": current_strength_name, "rank_relativo": rank_relativo, "fuerza_difusa": fuzzy_values, "outs": outs, "odds": odds, "equity_to_improve": equity}

# --- CLASE 4: PlayerProfiler ---
class PlayerProfiler:
    def __init__(self, opponents_data, graph_db=None):
        self.opponents_data = opponents_data
        self.graph_db = graph_db
        self.freq_map = {"baja": 0.2, "media": 0.5, "alta": 0.8}
        self.size_map = {"pequeño": 0.2, "moderado": 0.5, "grande": 0.8}
        self.fold_map = {"baja": 0.2, "media": 0.5, "alta": 0.8}

    def analyze_player(self, player_data):
        frecuencia = self.freq_map.get(player_data.bet_frequency, 0.5)
        tamano = self.size_map.get(player_data.bet_size, 0.5)
        fold = self.fold_map.get(player_data.fold_probability, 0.5)
        mu_agresivo = max(min(frecuencia, tamano), min(frecuencia, (1 - fold)))
        mu_conservador = min((1 - frecuencia), fold)
        mu_pasivo = min((1 - frecuencia), (1 - tamano))
        total = mu_agresivo + mu_conservador + mu_pasivo
        if total == 0: total = 1
        return {"mu_agresivo": round(mu_agresivo / total, 2), "mu_conservador": round(mu_conservador / total, 2), "mu_pasivo": round(mu_pasivo / total, 2), "mu_arriesgado": 0.0}

    def profile_opponents(self):
        profiles = {}
        for player_data in self.opponents_data:
            profiles[player_data.name] = self.analyze_player(player_data)
        return profiles

# --- CLASE 5: RecommendationEngine ---
class RecommendationEngine:
    def __init__(self, prob_calc, probabilistic_results, opponent_profiles, graph_db, game_state): # <-- AÑADIDO 'prob_calc'
        self.prob_calc = prob_calc # <-- AÑADIDO
        self.prob_results = probabilistic_results
        self.opponent_profiles = opponent_profiles
        self.graph_db = graph_db 
        self.game_state = game_state
        
        # (El resto de tu __init__ sigue igual)
        self.fuerza_difusa = probabilistic_results.get('fuerza_difusa', {})
        self.rank_relativo = probabilistic_results.get('rank_relativo', 0.0)
        self.equity_to_improve = probabilistic_results.get('equity_to_improve', 0.0)
        self.outs = probabilistic_results.get('outs', 0)
        self.current_strength = probabilistic_results.get('current_strength', "Carta Alta")
        self.hole_cards = game_state.hole_cards
        self.cached_rules = self._load_rules_from_neo4j() # <-- Movido aquí

    def _load_rules_from_neo4j(self): # <-- Esta es la lógica de Neo4j
        print("[Motor] Cargando reglas desde Neo4j...")
        try:
            query = """
            MATCH (r:Frame {tipo: 'Regla'})
            RETURN r.name AS name, r.accion AS action, r.descripcion AS description, 
                   r.certeza AS certeza, r.prioridad AS prioridad,
                   r.min_mu_debil AS min_mu_debil, 
                   r.etapa AS etapa, 
                   r.min_rank_relativo AS min_rank_relativo,
                   r.min_mu_agresivo AS min_mu_agresivo,
                   r.min_outs AS min_outs,
                   r.mano_especifica AS mano_especifica
            """
            results = self.graph_db.query(query)
            rules = [dict(record) for record in results]
            if not rules:
                print("[Motor] ADVERTENCIA: No se encontró ninguna regla en Neo4j. Usando fallback.")
                return []
            print(f"[Motor] {len(rules)} reglas cargadas exitosamente desde AuraDB.")
            return rules
        except Exception as e:
            print(f"[Motor] ERROR: No se pudieron cargar las reglas de Neo4j. {e}")
            return []

    def _build_cypher_query(self):
        """
        Construye una consulta Cypher dinámica que consume todas las nuevas propiedades.
        """
        
        # 1. Obtener los valores de la situación actual
        mu_fuerte = self.fuerza_difusa.get('mu_fuerte', 0.0)
        mu_media = self.fuerza_difusa.get('mu_media', 0.0)
        mu_debil = self.fuerza_difusa.get('mu_debil', 0.0)
        rank_relativo = self.prob_results.get('rank_relativo', 0.0)
        betting_round = self.game_state.betting_round
        
        mu_agresivo = 0.0
        if self.opponent_profiles:
            first_opponent_profile = next(iter(self.opponent_profiles.values()))
            mu_agresivo = first_opponent_profile.get('mu_agresivo', 0.0)
            
        # 2. Construir la consulta
        query = f"""
        MATCH (r:Frame {{tipo: 'Regla'}})
        WHERE
            // --- FILTROS DE FUERZA (Fuzzy Membership) ---
            (r.min_mu_fuerte IS NULL OR {mu_fuerte} >= r.min_mu_fuerte) AND
            (r.min_mu_media IS NULL OR {mu_media} >= r.min_mu_media) AND
            (r.min_mu_debil IS NULL OR {mu_debil} >= r.min_mu_debil) AND
            
            // --- FILTRO DE RANKING/VALOR (Para ReglaContraAgresivo / MaxValor) ---
            (r.min_rank_relativo IS NULL OR {rank_relativo} >= r.min_rank_relativo) AND
            
            // --- FILTROS DE OPONENTE (min/max) ---
            (r.min_mu_agresivo IS NULL OR {mu_agresivo} >= r.min_mu_agresivo) AND
            (r.max_mu_agresivo IS NULL OR {mu_agresivo} <= r.max_mu_agresivo) AND  // <-- Filtro de Pasividad
            
            // --- FILTRO DE PROYECTO (Equity) ---
            (r.min_outs IS NULL OR {self.outs} >= r.min_outs) AND
            (r.max_equity_to_improve IS NULL OR {self.prob_results.get('equity_to_improve', 0.0)} <= r.max_equity_to_improve) AND // <-- Filtro para Fold Draw Bajo
            
            // --- FILTRO DE CONTEXTO ---
            (r.etapa IS NULL OR r.etapa = '{betting_round}')
            
        // 3. Devolver la regla con mayor prioridad
        RETURN r.name AS name, r.accion AS action, r.descripcion AS description, r.certeza AS certeza, r.prioridad AS prioridad
        ORDER BY r.prioridad DESC
        LIMIT 1
        """
        print(f"[Motor] Consultando Neo4j con Cypher dinámico...")
        return query

    def _get_dynamic_reason(self, rule_name):
        # ... (código sin cambios)
        if rule_name == "ReglaContraAgresivo":
            return (
                f"La regla de Neo4j '{rule_name}' [cite: 970-980] se activó. "
                f"Tu mano ({self.current_strength}) es 'fuerte' (Rank: {self.rank_relativo}) "
                f"y tu oponente es 'agresivo' (mu_agresivo: {self.opponent_profiles.get('Opponent1', {}).get('mu_agresivo', 0.0)}). "
                f"La acción es apostar por valor."
            )
        elif rule_name == "ReglaManoDebilMuchosJugadores":
            return (
                f"La regla de Neo4j '{rule_name}' [cite: 953-959] se activó. "
                f"Tu mano ({self.current_strength}) es 'débil' (mu_debil: {self.fuerza_difusa.get('mu_debil', 0.0)}) "
                f"en la ronda de 'pre-flop'. Esta mano es la peor en póker."
            )
        elif rule_name == "ReglaProyectoConOdds":
            return (
                f"La regla de Neo4j '{rule_name}' [cite: 961-968] se activó. "
                f"Tu mano actual ({self.current_strength}) es 'débil', "
                f"PERO tienes un excelente proyecto (draw) con {self.outs} outs, dándote un {self.equity_to_improve}% de probabilidad de ganar. "
                f"Con tan buenas probabilidades, la acción correcta es pagar."
            )
        else:
            return "Se activó una regla desde la base de conocimiento de Neo4j."


    def determine_action(self):
        # 1. (Pre-check para ReglaAA)
        card1 = self.hole_cards[0][:-1] if self.hole_cards else ''
        card2 = self.hole_cards[1][:-1] if len(self.hole_cards) > 1 else ''
        
        # --- LÍNEA CORREGIDA (Arregla Bug 2) ---
        if (self.game_state.betting_round == "pre-flop" and 
            self.prob_calc._rank_to_value(card1) == 14 and 
            self.prob_calc._rank_to_value(card2) == 14):
             print("[Motor] ¡Regla de Neo4j activada (pre-check)!: ReglaAAPreflop")
             rule_name = "ReglaAAPreflop"
             rule = [r for r in self.cached_rules if r['name'] == rule_name][0] if self.cached_rules else {}
             return "Raise", "alta", "Tienes un Par de Ases en pre-flop [cite: 942-951]. Esta es la mejor mano inicial y debes apostar fuerte."

        # 2. Construir y ejecutar la consulta Cypher
        query = self._build_cypher_query()
        try:
            results = self.graph_db.query(query)
            matched_rule = results[0] if results else None
        except Exception as e:
            print(f"[Motor] ERROR: Falla al consultar reglas de Neo4j. {e}")
            matched_rule = None
        
        if matched_rule:
            rule_name = matched_rule.get('name', 'Regla Desconocida')
            print(f"[Motor] ¡Regla de Neo4j activada!: {rule_name}")
            action = matched_rule.get('action', 'Fold')
            confidence_factor = matched_rule.get('certeza', 0.75)
            reason = self._get_dynamic_reason(rule_name)
            if confidence_factor > 0.8: confidence_level = "alta"
            elif confidence_factor > 0.6: confidence_level = "media"
            else: confidence_level = "baja"
            return action, confidence_level, reason
        else:
            print("[Motor] (Fallback) No se activó ninguna regla de Neo4j, usando lógica de Python.")
            return self.determine_action_with_python_rules()

    def determine_action_with_python_rules(self):
        # (El fallback no cambia)
        recommended_action = "Fold"; confidence_level = "baja"; reason = ""
        # ... (lógica de fallback) ...
        hand_strength_level = "weak"
        if self.current_strength in ["Escalera", "Color", "Full House", "Póker", "Escalera de Color"]: hand_strength_level = "strong"
        elif self.current_strength in ["Un Par", "Dos Pares", "Trío"]: hand_strength_level = "medium"
        opponent_tendency = "balanced"
        if self.opponent_profiles:
            avg_agresivo = sum([p.get('mu_agresivo', 0) for p in self.opponent_profiles.values()]) / len(self.opponent_profiles)
            if avg_agresivo > 0.6: opponent_tendency = "aggressive/risky"
            elif avg_agresivo < 0.3: opponent_tendency = "conservative"
        else: opponent_tendency = "unknown"

        if hand_strength_level == "strong":
            recommended_action = "Raise"; confidence_level = "alta"
            reason = f"Tienes una mano 'fuerte' ({self.current_strength}). La estrategia es apostar por valor (Fallback)."
            if opponent_tendency == "conservative": reason += " Rival conservador (Fallback)."
            else: reason += " Rival agresivo (Fallback)."
            if self.current_strength in ["Full House", "Póker", "Escalera de Color"]:
                recommended_action = "All-in"; confidence_level = "muy alta"
                reason = f"Tienes 'the nuts' ({self.current_strength}). All-in (Fallback)."
        elif hand_strength_level == "medium":
            if opponent_tendency == "aggressive/risky":
                recommended_action = "Call"; confidence_level = "media"
                reason = f"Mano 'media' ({self.current_strength}) vs rival agresivo (Fallback)."
            else:
                recommended_action = "Raise"; confidence_level = "media"
                reason = f"Mano 'media' ({self.current_strength}) vs rival pasivo (Fallback)."
        else: # weak hand
            if self.equity_to_improve > 25:
                recommended_action = "Call"; confidence_level = "baja"
                reason = f"Mano 'débil' con proyecto ({self.equity_to_improve}% equity) (Fallback)."
            else:
                recommended_action = "Fold"; confidence_level = "alta"
                reason = "Mano 'débil' sin proyecto (Fallback)."
        return recommended_action, confidence_level, reason