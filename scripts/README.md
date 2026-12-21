# Scripts

Every script that changes state has an undo, and each pair is tested twice before dry run 1.

| Script | Undo | WP | Owner |
| :-- | :-- | :-- | :-- |
| `provision_pair.sh` | `reset_pair.sh` | 18 | Engineer A |
| `reset_pair.sh` | (re-provision) | 18 | Engineer A |
| `inject_agent_stop.sh` | `restore_agent.sh` | 16 | Engineer B |
| `inject_tunnel_shut.sh` | `restore_tunnel.sh` | 16 | Engineer B |
| `load_test_lab4.py` | none needed | 21 | Engineer A |

Scripts take a pair ID (`pair01` to `pair07`) and refuse anything else.
