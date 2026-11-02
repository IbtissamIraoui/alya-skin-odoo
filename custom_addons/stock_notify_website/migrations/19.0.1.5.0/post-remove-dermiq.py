def migrate(cr, version):
    cr.execute("DELETE FROM ir_config_parameter WHERE key = 'stock_notify_website.dermiq_api_key'")
