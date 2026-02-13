#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = 'yanzhizh'

import urllib
import urllib2
import sys
import os
import os.path
import json

if len(sys.argv) != 3:
    print('Usage: {0} <directory name> <padding character>'.format(sys.argv[0]))
    sys.exit(1)
url = 'http://127.0.0.1:8000/spadm/ama2json/rest'

automation_dir = sys.argv[1]
if not os.path.isdir(automation_dir):
    print('{0} is not a directory!'.format(automation_dir))
    sys.exit(1)
if sys.argv[2] not in ['0', 'f', 'F']:
    print('padding character can only be "0" of "f"')
    sys.exit(1)

for dirname, dirs, files in os.walk(automation_dir):
    for filename in files:
        if not filename.endswith('.result'):
            continue
        result_file = os.path.join(dirname, filename)
        print('processing result file {0}'.format(result_file))
        try:
            with open(result_file) as result_file_fp:
                result_str = result_file_fp.read()
                rest_data = {'padding': sys.argv[2], 'result_file': result_str}
                result_fp = urllib2.urlopen(url, urllib.urlencode(rest_data))
                result_json = json.loads(result_fp.read())
                errors = result_json.get('errors')
                if errors:
                    for key in errors:
                        print(key+':')
                        for error in errors[key]:
                            print(error)
                else:
                    with open(result_file+'.json', 'w') as result_json_fp:
                        result_json_fp.writelines(map(lambda x: x+'\n', result_json.get('data')))
        except IOError, e:
            print(e)
            sys.exit(1)
