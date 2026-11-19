# Copyright 2026 PE-Vericore Contributors
# Licensed under the Apache License, Version 2.0

"""WebSocket server entrypoint for the PE-Vericore PLE-Bench agent harness."""

from __future__ import annotations

import harness
import taskbridge

if __name__ == "__main__":
  taskbridge.run(harness.solve)
