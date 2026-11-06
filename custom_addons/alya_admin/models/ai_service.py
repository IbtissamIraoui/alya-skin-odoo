import logging
import time

from odoo import models

_logger = logging.getLogger(__name__)


class AlyaAIService(models.AbstractModel):
    _inherit = "alyaskin.ai.service"

    def _log_call(self, reference, provider, started, status, detail=""):
        super()._log_call(reference, provider, started, status, detail)
        duration = time.monotonic() - started
        # Le journal ne doit jamais faire échouer une analyse payée.
        try:
            with self.env.cr.savepoint():
                self.env["alya.ai.call"].sudo()._record(reference, provider, duration, status, detail)
        except Exception:
            _logger.exception("Journal des appels IA Alya non enregistré pour %s", reference or "-")
