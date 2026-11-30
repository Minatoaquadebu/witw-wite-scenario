"""Install or disable native scenario-conditional nationality and HQ rules."""
import argparse,json
from assault_hq_plus_one import select_game
from scenario_scope import command
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('apply','preview','restore'))
    p.add_argument('--pid',type=int)
    a=p.parse_args()
    print(json.dumps(command(a.pid or select_game(),a.action)))
