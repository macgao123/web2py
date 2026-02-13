# -*- coding: utf-8 -*-
from multiprocessing import Pool
import xmlrpclib
import pickle


def query_ecms(cr):
    try:
        ecms_attrs = ['featid', 'tester', 'run']
        ecms_cmd = 'tmsquery -y select {0} where probnum="{1}"'
        cmd = ecms_cmd.format(','.join(ecms_attrs), cr['cr_number'])
        rpcserver = xmlrpclib.ServerProxy('http://135.3.26.238:8765')
        crstr_ecms = pickle.loads(rpcserver.run_cmd(cmd))
        cr_ecms = map(lambda x: x.split('@'), crstr_ecms.split('\n')[:-1])
        if cr_ecms:
            return dict(cr, **dict(zip(ecms_attrs, cr_ecms[0])))
        else:
            return cr
    except KeyError, e:
        return cr
    except xmlrpclib.Fault, e:
        return cr
    except pickle.PickleError, e:
        return cr
    except IndexError, e:
        return cr


def query_ccms(query_info):
    ccms_attrs = ['cr_number', 'state', 'cr_type', 'category', 'product', 'severity', 'priority', 'create_date',
                  'sub_system', 'cust_doc_change', 'planned_date', 'found_in_pcs', 'phase_found', 'site_mastered',
                  'creator', 'creator_full', 'owner', 'owner_full', 'owner_dept', 'tmgr', 'tmgr_full',
                  'hw_pcn_required', 'abstract']
    ccms_cmd = "udump_db  -p spa -obj CR -sep '~' -no_map -attr {0} -where " + '"'
    ccms_cmd += "product='spa' and sub_system='SUREPAY' and phase_found='{1[phase_found]}'"
    ccms_cmd += "and create_date >= to_date('{1[start_date]} 00:00:01','yyyy-MM-dd HH24:mi:ss')"
    ccms_cmd += "and create_date <= to_date('{1[end_date]} 23:59:59','yyyy-MM-dd HH24:mi:ss')" + '"'
    ccms_cmd = ccms_cmd.format(','.join(ccms_attrs), query_info)

    try:
        import time
        rpcserver = xmlrpclib.ServerProxy('http://135.2.243.122:8765')
        crstr = pickle.loads(rpcserver.run_cmd(ccms_cmd))
        crs_ccms = map(lambda x: dict(zip(ccms_attrs, x)),
                       map(lambda y: y.split('~'),
                           crstr[crstr.find('%enddescription')+16:].split('\n')[:-1]))
        pool = Pool(15)
        crs = pool.map(query_ecms, crs_ccms)
        pool.close()
    except xmlrpclib.Fault, e:
        return False, "Can't connect to RPC service on 135.2.243.122"
    return True, crs
