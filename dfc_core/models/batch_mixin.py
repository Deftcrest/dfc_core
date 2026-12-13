from odoo import fields, models


class DfcBatchMixin(models.AbstractModel):
    """State machine and counters shared by every long-running Deftcrest job.

    Work is processed in chunks by a cron job (no queue_job dependency), so it
    runs on Community, Enterprise and Odoo.sh without HTTP timeouts.
    """

    _name = "dfc.batch.mixin"
    _description = "Deftcrest batch job"

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("parsed", "Parsed"),
            ("previewed", "Previewed"),
            ("running", "Running"),
            ("done", "Done"),
            ("failed", "Failed"),
            ("rolled_back", "Rolled back"),
        ],
        default="draft",
        required=True,
        copy=False,
    )
    total_rows = fields.Integer(readonly=True, copy=False)
    processed_rows = fields.Integer(readonly=True, copy=False)
    error_message = fields.Text(readonly=True, copy=False)
    chunk_size = fields.Integer(default=500)

    def _dfc_progress(self):
        self.ensure_one()
        return (self.processed_rows / self.total_rows * 100.0) if self.total_rows else 0.0
