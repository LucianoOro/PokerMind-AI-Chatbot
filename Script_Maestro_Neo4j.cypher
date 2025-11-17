/* --- 1. RESET (OPCIONAL) --- */
MATCH (n) DETACH DELETE n;

/* --- 2. FRAMES CENTRALES Y SLOTS (De PG1) --- */

MERGE (jug:Frame {name:'Jugador'});
MERGE (man:Frame {name:'Mano'});
MERGE (eva:Frame {name:'Evaluacion'});
MERGE (dec:Frame {name:'Decision'});
MERGE (est:Frame {name:'Estilo'});
MERGE (ag:Frame {name:'Agresivo'})-[:ES_UNA]->(est);
MERGE (co:Frame {name:'Conservador'})-[:ES_UNA]->(est);
MERGE (ar:Frame {name:'Arriesgado'})-[:ES_UNA]->(est);
MERGE (pa:Frame {name:'Pasivo'})-[:ES_UNA]->(est);
MERGE (s_hc:Slot {name:'CartasPropias'})<-[:HAS_SLOT]-(man);
MERGE (s_bd:Slot {name:'CartasMesa'})<-[:HAS_SLOT]-(man);
MERGE (s_et:Slot {name:'Etapa'})<-[:HAS_SLOT]-(man);
MERGE (s_outs:Slot {name:'Outs'})<-[:HAS_SLOT]-(eva);
MERGE (s_rank:Slot {name:'RankingRelativo'})<-[:HAS_SLOT]-(eva);
MERGE (s_mu_debil:Slot {name:'mu_fortaleza_debil'})<-[:HAS_SLOT]-(eva);
MERGE (s_mu_media:Slot {name:'mu_fortaleza_media'})<-[:HAS_SLOT]-(eva);
MERGE (s_mu_fuerte:Slot {name:'mu_fortaleza_fuerte'})<-[:HAS_SLOT]-(eva);
MERGE (s_freq:Slot {name:'FrecuenciaApuestasPct'})<-[:HAS_SLOT]-(jug);
MERGE (s_bets:Slot {name:'TamApuestaPctPozo'})<-[:HAS_SLOT]-(jug);
MERGE (s_fold:Slot {name:'ProbFoldPct'})<-[:HAS_SLOT]-(jug);
MERGE (s_mu_agre:Slot {name:'mu_agresivo'})<-[:HAS_SLOT]-(jug);
MERGE (s_acc:Slot {name:'Accion'})<-[:HAS_SLOT]-(dec);
MERGE (s_conf:Slot {name:'Confianza'})<-[:HAS_SLOT]-(dec);
MERGE (s_reg:Slot {name:'ReglaAplicada'})<-[:HAS_SLOT]-(dec);
MERGE (jug)-[:PARTICIPA_EN]->(man);
MERGE (eva)-[:EVALUA]->(man);
MERGE (dec)-[:PARA]->(man);
MERGE (dec)-[:BASADA_EN]->(eva);
MERGE (jug)-[:TIENE_ESTILO]->(est);
MERGE (fold:Frame {name:'Fold'});
MERGE (check:Frame {name:'Check'});
MERGE (call:Frame {name:'Call'});
MERGE (raise:Frame {name:'Raise'});
MERGE (allin:Frame {name:'AllIn'});
MERGE (fold)-[:ES_VALOR_DE]->(s_acc);
MERGE (check)-[:ES_VALOR_DE]->(s_acc);
MERGE (call)-[:ES_VALOR_DE]->(s_acc);
MERGE (raise)-[:ES_VALOR_DE]->(s_acc);
MERGE (allin)-[:ES_VALOR_DE]->(s_acc);
MERGE (preflop:Frame {name:'Preflop'});
MERGE (flop:Frame {name:'Flop'});
MERGE (turn:Frame {name:'Turn'});
MERGE (river:Frame {name:'River'});
MERGE (preflop)-[:ES_VALOR_DE]->(s_et);
MERGE (flop)-[:ES_VALOR_DE]->(s_et);
MERGE (turn)-[:ES_VALOR_DE]->(s_et);
MERGE (river)-[:ES_VALOR_DE]->(s_et);

/* --- 3. REGLAS DE INFERENCIA (DATA-DRIVEN) --- */

MERGE (regla:Frame {name:'Regla'});
MERGE (s_prioridad:Slot {name:'Prioridad'})<-[:HAS_SLOT]-(regla);
MERGE (s_certeza:Slot {name:'FactorCerteza'})<-[:HAS_SLOT]-(regla);

// Regla 1: Par de Ases (Pre-flop) [cite: 942-951]
MERGE (r1:Frame {name:'ReglaAAPreflop', tipo:'Regla'})
SET r1.descripcion = 'Tienes un Par de Ases en pre-flop. Esta es la mejor mano inicial y debes apostar fuerte.',
    r1.accion = 'Raise', r1.prioridad = 10, r1.certeza = 0.95,
    r1.etapa = 'pre-flop', r1.mano_especifica = 'AA'
MERGE (r1)-[:ES_UNA]->(regla) MERGE (r1)-[:RECOMIENDA]->(raise);

// Regla 2: Mano Débil (Pre-flop) [cite: 953-959]
MERGE (r2:Frame {name:'ReglaManoDebilMuchosJugadores', tipo:'Regla'})
SET r2.descripcion = 'Tu mano actual es muy débil y estás en pre-flop. La mejor opción es retirarse.',
    r2.accion = 'Fold', r2.prioridad = 8, r2.certeza = 0.85,
    r2.min_mu_debil = 0.7, r2.etapa = 'pre-flop'
MERGE (r2)-[:ES_UNA]->(regla) MERGE (r2)-[:RECOMIENDA]->(fold);

// Regla 3: Proyecto (Draw) [cite: 961-968]
MERGE (r3:Frame {name:'ReglaProyectoConOdds', tipo:'Regla'})
SET r3.descripcion = 'Tu mano actual es débil, PERO tienes un excelente proyecto (draw) con buenas probabilidades de ganar. Es rentable pagar.',
    r3.accion = 'Call', r3.prioridad = 7, r3.certeza = 0.75,
    r3.min_outs = 8, r3.min_equity_to_improve = 25.0 // (Propiedad añadida)
MERGE (r3)-[:ES_UNA]->(regla) MERGE (r3)-[:RECOMIENDA]->(call);

// Regla 4: Mano Fuerte vs. Agresivo [cite: 970-980]
MERGE (r4:Frame {name:'ReglaContraAgresivo', tipo:'Regla'})
SET r4.descripcion = 'Tu mano es fuerte y tu oponente es agresivo. La estrategia es apostar por valor para extraer ganancias.',
    r4.accion = 'Raise', r4.prioridad = 9, r4.certeza = 0.8,
    r4.min_rank_relativo = 0.7, r4.min_mu_agresivo = 0.6,
    r4.etapa = 'flop'
MERGE (r4)-[:ES_UNA]->(regla) MERGE (r4)-[:RECOMIENDA]->(raise);

// Regla 5: Mano Media vs. Pasivo
MERGE (r5:Frame {name:'ReglaMediaVsPasivo', tipo:'Regla'})
SET r5.descripcion = 'Tienes una mano media y tu oponente es pasivo. Es la situación ideal para apostar por valor (value bet).',
    r5.accion = 'Raise', r5.prioridad = 6, r5.certeza = 0.75,
    r5.min_mu_media = 0.7, r5.max_mu_agresivo = 0.4,
    r5.etapa = 'flop'
MERGE (r5)-[:ES_UNA]->(regla) MERGE (r5)-[:RECOMIENDA]->(raise);

// Regla 6: Mano Media vs. Agresivo
MERGE (r6:Frame {name:'ReglaMediaVsAgresivo', tipo:'Regla'})
SET r6.descripcion = 'Tienes una mano media contra un rival agresivo. Es mejor pagar (Call) para controlar el pozo y obtener más información.',
    r6.accion = 'Call', r6.prioridad = 5, r6.certeza = 0.65,
    r6.min_mu_media = 0.7, r6.min_mu_agresivo = 0.6,
    r6.etapa = 'flop'
MERGE (r6)-[:ES_UNA]->(regla) MERGE (r6)-[:RECOMIENDA]->(call);

// Regla 7: All-in por Valor Máximo
MERGE (r7:Frame {name:'ReglaMaxValor', tipo:'Regla'})
SET r7.descripcion = '¡Tienes la mejor mano posible (the nuts)! La estrategia es ir All-in para maximizar tus ganancias.',
    r7.accion = 'AllIn', r7.prioridad = 10, r7.certeza = 0.99,
    r7.min_rank_relativo = 0.8
MERGE (r7)-[:ES_UNA]->(regla) MERGE (r7)-[:RECOMIENDA]->(allin);

// Regla 8: Mano Débil (Proyecto en Turn o Fold)
MERGE (r8:Frame {name:'ReglaFoldDrawBajo', tipo:'Regla'})
SET r8.descripcion = 'Tu mano es débil con un proyecto de baja probabilidad (menos del 25% de equity). Lo mejor es retirarse para no perder más fondos.',
    r8.accion = 'Fold', r8.prioridad = 8, r8.certeza = 0.90, // Prioridad 8 (más alta que Prio 7 de Call)
    r8.max_equity_to_improve = 25.0, r8.etapa = 'turn'
MERGE (r8)-[:ES_UNA]->(regla) MERGE (r8)-[:RECOMIENDA]->(fold);

// Regla 9: Mano Media vs. Pasivo en el River
MERGE (r9:Frame {name:'ReglaRiverMediaVsPasivo', tipo:'Regla'})
SET r9.descripcion = 'Tienes una mano media y tu oponente es pasivo en el river. Es la situación ideal para una apuesta final por valor (value bet).',
    r9.accion = 'Raise', r9.prioridad = 3, r9.certeza = 0.70,
    r9.min_mu_media = 0.7, r9.max_mu_agresivo = 0.3, r9.etapa = 'river'
MERGE (r9)-[:ES_UNA]->(regla) MERGE (r9)-[:RECOMIENDA]->(raise);

// Regla 10: Bluff Puro en el River
MERGE (r10:Frame {name:'ReglaBluffRiver', tipo:'Regla'})
SET r10.descripcion = 'Tu mano es muy débil y no hay outs. Tu rival es pasivo, lo que te da una excelente oportunidad para bluffear y robar el pozo.',
    r10.accion = 'Raise', r10.prioridad = 7, r10.certeza = 0.60,
    r10.min_mu_debil = 0.9, r10.max_mu_agresivo = 0.3, r10.min_outs = 0, r10.etapa = 'river' 
MERGE (r10)-[:ES_UNA]->(regla) MERGE (r10)-[:RECOMIENDA]->(raise);

// Regla 11: Par Medio Pre-Flop
MERGE (r11:Frame {name:'ReglaParMedioPreflop', tipo:'Regla'})
SET r11.descripcion = 'Tienes un par de fuerza media en preflop. Esta es una jugada estándar y debes apostar para obtener valor.',
    r11.accion = 'Raise', r11.prioridad = 9, r11.certeza = 0.85,
    r11.min_mu_media = 0.5, r11.etapa = 'pre-flop' 
MERGE (r11)-[:ES_UNA]->(regla) MERGE (r11)-[:RECOMIENDA]->(raise);