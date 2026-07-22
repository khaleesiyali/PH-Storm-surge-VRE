import argparse

import part1_hazard_map_validation as part1
import part2_surge_model as part2
import animate


def main():
    ap = argparse.ArgumentParser(
        description="Run the full 'One Map Is Not Enough' analysis pipeline.")
    ap.add_argument("--skip-part1", action="store_true",
                    help="skip the GIS hazard-map validation (needs shapefiles)")
    ap.add_argument("--skip-animations", action="store_true",
                    help="skip the (slower) GIF/MP4 animations")
    args = ap.parse_args()

    if not args.skip_part1:
        part1.main()
    part2.main()
    if not args.skip_animations:
        animate.main()
    print("all done")


if __name__ == "__main__":
    main()
