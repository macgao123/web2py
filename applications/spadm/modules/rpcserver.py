#!/usr/bin/env python
# -*- coding: utf-8 -*-
from subprocess import check_output
from SimpleXMLRPCServer import SimpleXMLRPCServer
from SocketServer import ForkingMixIn
import socket, pickle

class ThreadXMLRPCServer(ForkingMixIn, SimpleXMLRPCServer): pass

def run_cmd(cmd):
    ret_data = pickle.dumps(check_output(cmd, shell=True))
    return ret_data

svr = ThreadXMLRPCServer((socket.gethostbyname(socket.gethostname()), 8765), allow_none=True)
svr.register_function(run_cmd)
print("Start XMLRPC server")
svr.serve_forever()
