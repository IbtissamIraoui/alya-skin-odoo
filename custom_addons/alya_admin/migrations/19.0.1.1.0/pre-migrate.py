def migrate(cr, version):
    # alya.ai.config était un assistant (TransientModel) : ses lignes temporaires sont retirées,
    # la fiche unique est recréée depuis les paramètres alyaskin_ai.* à la première ouverture.
    cr.execute("SELECT to_regclass('alya_ai_config')")
    if cr.fetchone()[0]:
        cr.execute("DELETE FROM alya_ai_config")
