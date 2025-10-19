import numpy as np
def main(params):
    name = params.get('name','')
    haha = params.get('haha', '')  
    sb = params.get('sb', '')  
    return {'message': f'999函数 {name},tp:{haha},\n"sb:{sb}'}
