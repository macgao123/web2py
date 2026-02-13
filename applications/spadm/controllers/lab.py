import datetime, json, os, sys
import time, subprocess
import tempfile
import logging

kafkaServer = '100.67.160.152'

logger = logging.getLogger("web2py.app.spadm")
logger.setLevel(logging.DEBUG)

def index():
    redirect(URL(f='kvmatca'))

@auth.requires_login()
def ticket():
    return dict()

def error():
    err = request.vars['error']
    return dict(err = err)

@auth.requires_login()
def kvmass():
    xmail = session.auth['user']['email']
    rows = db((db.kvmlabusage.email == xmail) & (db.kvmlabusage.free == 'no')).select(
        db.kvmlabusage.labname, 
        db.kvmlabusage.datefrom, 
        db.kvmlabusage.dateto, 
        db.kvmlabusage.release, 
        db.kvmlabusage.featureid, 
        db.kvmlabusage.ptversion, 
        db.kvmlabusage.ss7, 
        db.kvmlabusage.dbtype, 
        db.kvmlabusage.ndbversion
    )
    kvmlen = len(rows)
    return dict(kvmlab_rows=rows, kvmlen=kvmlen)

def ass_action():
    lab = request.vars['labname']
    labrow = db(db.kvmlabusage.labname == lab).select().first()
 
    if 'return' in request.vars:
         labrow.update_record(free='yes')
         redirect(URL('lab', 'kvmass'))

    if 'extend' in request.vars:
        if not request.vars['dateto']:
            error = "Please input the date!"
            redirect(URL('lab', 'error', vars=dict(error = error)))
        
        # now = datetime.datetime.now()
        current_dateto = datetime.datetime.combine(labrow['dateto'], datetime.datetime.min.time())
        input_dateto = datetime.datetime.strptime(request.vars['dateto'], '%Y-%m-%d')

        # delta = end - now
        delta = input_dateto - current_dateto
        if delta.days < 0 or delta.days > 15:
            error = 'Wrong dates are input. The end date should be later than now and duration should be less than 15 days!'
            redirect(URL('lab', 'error', vars=dict(error = error)))

        labrow.update_record(dateto=request.vars['dateto'])
        redirect(URL('lab', 'kvmass'))

    if 'transfer' in request.vars:
        if not request.vars['email']:
            return "Please input the email of new lab owner!"
        else:
            labrow.update_record(email=request.vars['email'])
            redirect(URL('lab', 'kvmass'))
            
    redirect(URL('lab', 'kvmass'))
#
#def attasks(atstr):
#    fn = tempfile.NamedTemporaryFile(suffix='.txt').name
#    os.mknod(fn)
#    with open(fn, 'w') as f:
#        f.write(atstr)
#    subprocess.call('at now < {0}'.format(fn), shell=True)
#
def int_trt(subject_name, title, comment, args=''):
    now = datetime.datetime.now()
    nowstr = now.strftime('%Y-%m-%d %H:%M:%S')
    try:
        user = session.auth['user']['cil']
    except:
        user = session.token['cil']
    try:
        crtmail = session.auth['user']['email']
    except:
        crtmail = session.token['email']

    db.trticket.insert(
        labuser = user,
        email = crtmail,
        status = 'opened',
        credate = nowstr,
        tickettype = subject_name,
        ticketcmt = title,
        title = comment,
        ticketargs = args
    )
    row_tr = db((db.trticket.credate == nowstr) & (db.trticket.labuser == user)).select().first()
    return (row_tr.id, crtmail, user)

@auth.requires_login()
def kvmrst():
    xmail = session.auth['user']['email']
    rows = db((db.kvmlabusage.email == xmail) & (db.kvmlabusage.free == 'no')).select(db.kvmlabusage.labname)
    
    logger.debug('lab.py >> kvmrst >> rows: {}'.format(rows))
    
    lablist = rows or [ 'None' ]
    return dict(lablist=lablist)

def kvmrst_action():
    labs = []
    if request.vars['labs']:
        if isinstance(request.vars['labs'], list):
            labs = request.vars['labs']
        else:
            labs = [ request.vars['labs'] ]

    action = request.vars['oprst']
    
    if len(labs) > 0:
        newlabs = ','.join(labs)
        subject_name = 'KVM Restart'
        title = 'KVM ' + action + ' on:' + ' ' + newlabs
        comment = title
        tid = int_trt(subject_name, title, comment)
        send_notification(subject_name, tid[1], tid[2])
        subprocess.call("nohup /home/ainet/web2py/applications/spadm/pyscripts/rerst.py {0} {1} {2} > /tmp/log_{0}.log 2>&1 &".format(newlabs, tid[0], action), shell=True)
    
    redirect(URL('lab', 'labsupport'))    

@auth.requires_login()
def kvminstall():
    with open('applications/spadm/static/lab/rel.json', 'r') as f:
        release = json.loads(f.read())
    with open('applications/spadm/static/lab/ndb.json', 'r') as f1:
        ndbv = json.loads(f1.read())
    with open('applications/spadm/static/lab/pt.json', 'r') as f2:
        ptv = json.loads(f2.read())
    
    ptversion = ptv[release[0]]
    ndbs = ndbv[ptversion[0][:3]]
    ndbversion = ndbs.keys()
    ndbversion.sort()
    ndbversion.reverse()
    xmail = session.auth['user']['email']
    rows = db((db.kvmlabusage.email == xmail) & (db.kvmlabusage.free == 'no') & ((db.kvmlabusage.labtype == 'KVM ATCA') | (db.kvmlabusage.labtype == 'Openstack-OCS'))).select(db.kvmlabusage.labname)
    lablist = rows or [ 'None' ]
    return dict(release=release, ndbs=ndbs, ndbversion=ndbversion, ptversion=ptversion, lablist=lablist)

def kvminstall_action():
    if isinstance(request.vars['labs'], list):
        labs = request.vars['labs'] 
    else:
        labs = [ request.vars['labs'] ]
    
    newlabs = ','.join(labs)
    subject_name = 'KVM Reinstall'
    title = 'KVM Reinstall on:' + ' ' + newlabs
    comment = title
    tid = int_trt(subject_name, title, comment)
    send_notification(subject_name, tid[1], tid[2])
    
    ndbpath = request.vars['ndbversion'] or 'NA'
    rec = {
        'labtype': 'KVM ATCA',
        'labname': newlabs, 
        'ptversion': request.vars['ptversion'], 
        'ss7': request.vars['ss7type'], 
        'ndbpath': ndbpath,
        'testtype': 'DFT',
        'trid': tid[0],
        'installtype': 'REINSTALL'
    } 
    with open("/tmp/task.json", "w") as outfile:
        json.dump(rec, outfile)

    #subprocess.call('/opt/kafka/bin/kafka-console-producer.sh --broker-list {}:9092 --topic lab_install < /tmp/task.json'.format(kafkaServer), shell=True) 
    subprocess.call("nohup /home/ainet/web2py/applications/spadm/pyscripts/mcasinstall.py {0} {1} {2} {3} {4} {5} NEW > /tmp/log_{0}.log 2>&1 &".format(newlabs, request.vars['ptversion'], request.vars['ss7type'], ndbpath, 'DFT', tid[0]), shell=True)

    redirect(URL('lab', 'labsupport'))

@auth.requires_login()
def esminstall():
    xmail = session.auth['user']['email']
    rows = db((db.kvmlabusage.email == xmail) & (db.kvmlabusage.free == 'no') & (db.kvmlabusage.labtype == 'KVM eSM')).select(db.kvmlabusage.labname)
    lablist = rows or [ 'None' ]
    return dict(lablist=lablist)

def esminstall_action():
    if isinstance(request.vars['labs'], list):
        labs = request.vars['labs']
    else:
        labs = [request.vars['labs']]

    newlabs = ','.join(labs)
    subject_name = 'KVM eSM Reinstall'
    title = 'KVM eSM Reinstall on:' + ' ' + newlabs
    comment = title
    tid = int_trt(subject_name, title, comment)
    send_notification(subject_name, tid[1], tid[2])

    rec = {
        'labtype': 'KVM eSM',
        'labname': newlabs, 
        'ptversion': request.vars['ptversion'], 
        'ss7': 'NA', 
        'ndbpath': 'NA',
        'testtype': 'DFT',
        'trid': tid[0],
        'installtype': 'REINSTALL'
    } 
    with open("/tmp/task.json", "w") as outfile:
        json.dump(rec, outfile)

    #subprocess.call('/opt/kafka/bin/kafka-console-producer.sh --broker-list {}:9092 --topic lab_install < /tmp/task.json'.format(kafkaServer), shell=True)
    subprocess.call("nohup /home/ainet/web2py/applications/spadm/pyscripts/esminstall.py {0} {1} {2} NEW > /tmp/log_{0}.log 2>&1 &".format(newlabs, request.vars['ptversion'], tid[0]), shell=True)

    redirect(URL('lab', 'labsupport'))

@auth.requires_login()
def spadb():
    fn1 = 'applications/spadm/static/lab/sparel.json'  
    with open(fn1, 'r') as f1:
        rellist = json.loads(f1.read())

    fn2 = 'applications/spadm/static/lab/spadb.json'
    with open(fn2, 'r') as f:
        output = json.loads(f.read())
    
    spaset=output['spaset']
    dbset1=output['dbset1']
    dbset2=output['dbset2']
    dbset3=output['dbset3']
    
    xmail = session.auth['user']['email']
    rows = db((db.kvmlabusage.email == xmail) & (db.kvmlabusage.free == 'no') & ((db.kvmlabusage.labtype == 'KVM ATCA') | (db.kvmlabusage.labtype == 'Openstack-OCS'))).select(db.kvmlabusage.labname)
    lablist = rows or [ 'None' ]

    return dict(rel_list=rellist, lablist=lablist, spaset=spaset, dbset1=dbset1, dbset2=dbset2, dbset3=dbset3)

def spadb_action():
    subject_name = 'Install/Delete SPA & DB'
    title = 'Install/Delete SPA & DB'
    comment = ''
    new_args = {}
    
    logger.debug('lab.py >> spadb_action >> request.vars: {}'.format(request.vars))
    
    for param in request.vars:
        if isinstance(request.vars[param], list):
            new_args.update({param: ','.join(request.vars[param])})
        else:
            new_args.update({param: request.vars[param]})

    delspa,deldb='',''
    if 'delspa' in new_args:
        delspa = new_args['delspa']
    
    if 'deldb1' in new_args:
        deldb = new_args['deldb1']

    if new_args['deldb2']:
        deldb += ',' + new_args['deldb2']
    
    delstr = 'Delete - LAB:{0}, SPA:{1}, DB:{2};'.format(new_args['mylab'], delspa, deldb)
    comment += delstr
    new_args['deldb'] = deldb
    new_args['delspa'] = delspa

    insspa = ''
    if 'insspa' in new_args:
        insspa = new_args['insspa']
    
    insdb_list = []
    if 'insdb1' in new_args:
        insdb_list.extend(new_args['insdb1'].split(','))
    if request.vars['otherdb']:
        insdb_list.extend(request.vars['otherdb'].split(','))
    if 'insdb2' in new_args:
        insdb_list.extend(new_args['insdb2'].split(','))
    if 'insdb3' in new_args:
        insdb_list.extend(new_args['insdb3'].split(','))
    insdb = ','.join(insdb_list)    
    
    logger.debug('lab.py >> spadb_action >> insspa: {}   insdb: {}'.format(insspa, insdb))
    
    insstr = 'Install - LAB:{0}, SPA:{1}, DB:{2}, Release:{3}'.format(new_args['mylab'], insspa, insdb, request.vars['release'])
    comment += insstr 
    new_args['insdb'] = insdb
    new_args['insspa'] = insspa
    
    logger.debug('lab.py >> spadb_action >> new_args: {}'.format(json.dumps(new_args)))
    ticket_record = int_trt(subject_name, title, comment, args=json.dumps(new_args))
    
    send_notification(subject_name, ticket_record[1], ticket_record[2])

    labName = new_args['mylab']
    dft = new_args['dftn']    
    trid = ticket_record[0]

    rows = db(db.mcasinstall.labname == labName).select()
    if rows: 
        logger.debug('lab.py >> spadb_action: schedule a SPA & DB task {} in spainstall for {} undergoing installation'.format(trid, labName))
        db.spainstall.insert(
            labname = labName,
            release = request.vars['release'],
            spas = insspa, 
            dbs = insdb, 
            trid = trid,
            dftn = dft
        )
    else:
        logger.debug('lab.py >> spadb_action: {}: immediately add SPA & DB task {} into the queue'.format(labName, trid))
        rec = {
            'labname': labName, 
            'trid': trid
        } 
        with open("/tmp/spadb-task.json", "w") as outfile:
            json.dump(rec, outfile)

        #subprocess.call('/opt/kafka/bin/kafka-console-producer.sh --broker-list {}:9092 --topic spadb_task < /tmp/spadb-task.json'.format(kafkaServer), shell=True)
        subprocess.call('nohup /home/ainet/web2py/applications/spadm/pyscripts/act_spadb.py {0} &'.format(trid), shell=True)
    
    redirect(URL('lab', 'labsupport'))

@auth.requires_membership('admin')
def ticketadmin():
    rows_kvmticket = db((db.kvmticket.status != "closed") & (db.kvmticket.valid != 'dirty')).select(
        db.kvmticket.id,
        db.kvmticket.labuser,
        db.kvmticket.datefrom,
        db.kvmticket.dateto,
        db.kvmticket.extno,  
        db.kvmticket.ptversion,
        db.kvmticket.dbtype,
        db.kvmticket.ndbversion,
        db.kvmticket.spa,
        db.kvmticket.release,
        db.kvmticket.testtype,
        db.kvmticket.customerdata,
        db.kvmticket.featureid,
        db.kvmticket.manager,
        db.kvmticket.labtype,
        db.kvmticket.status,
        db.kvmticket.ss7,
        db.kvmticket.email,
        db.kvmticket.ha,
        db.kvmticket.hawith,
        db.kvmticket.mate,
        db.kvmticket.matewith,
        db.kvmticket.number                                                
    ) 
    rows_labusage = db(db.kvmlabusage.free == 'yes').select(
        db.kvmlabusage.labname,
        db.kvmlabusage.labtype,
        orderby='labname ASC'
    )
    rows_trticket = db((db.trticket.status != 'closed') & (db.trticket.valid != 'dirty')).select(
        db.trticket.id,
        db.trticket.title,
        db.trticket.ticketcmt,
        db.trticket.status,
        db.trticket.labuser,
        db.trticket.tickettype
    )
    return dict(kvm_rows = rows_kvmticket, lab_rows = rows_labusage, tr_rows = rows_trticket)

def closetr():
    try:
        user = session.auth['user']['cil']
    except:
        user = session.token['cil']

    row = db(db.trticket.id == int(request.vars['id'])).select().first()
    if 'revoke' in request.vars:
        row.update_record(valid='dirty')
        mail.send(row.email, subject='{0}:{1} Canceled'.format(row.tickettype, row.title), message='Hi, {0}\n\nYour ticket: {1} is canceled, please know that.\n\nThanks'.format(row.labuser, row.title))
    else:
        now = datetime.datetime.now()
        nowstr = now.strftime('%Y-%m-%d %H:%M:%S')
        row.update_record(status='closed',clsdate=nowstr,spenttime=request.vars['spenttime'],tktor=user)
        mail.send(row.email, subject='{0}:{1} finished'.format(row.tickettype, row.title), message='Hi, {0}\n\nYour ticket: {1} is finished, please know that.\n\nThanks'.format(row.labuser, row.title))

    return redirect(URL('lab', 'ticketadmin'))

def validateAssignedOcsLab(lab, ptversion):
    valid = True
    error = ''    

    if ptversion.startswith('5.') and not lab.startswith('USSP0'):
        valid = False
        error = 'Invalid lab assigned. USSP0x labs are dedicated for MCAS 5.x.'

    return valid, error


def closekvm():
    now = datetime.datetime.now()
    nowstr = now.strftime('%Y-%m-%d %H:%M:%S')
    try:
        user = session.auth['user']['cil']
    except:
        user = session.token['cil']
    
    print('lab.py >> closekvm >> request.vars: {}'.format(request.vars))
    logger.debug('lab.py -> closekvm with {}'.format(request.vars))
    
    row = db(db.kvmticket.id == int(request.vars['id'])).select().first()

    if 'revoke' in request.vars:
        row.update_record(valid='dirty')
        mail.send(row.email, subject='Your ticket was canceled', message='Hi, {0}\n\nYour ticket was cancelled.\n\nThanks'.format(row.labuser))
 
    elif 'assign' in request.vars:
        if isinstance(request.vars['labname'], list):
            labs = request.vars['labname']
        else:
            labs =[request.vars['labname']]
             
        for lab in labs:
            labrow = db(db.kvmlabusage.labname == lab).select().first()
            
            if labrow['labtype'] == 'KVM ATCA' or labrow['labtype'] == 'Openstack-OCS': 

                if labrow['labtype'] == 'Openstack-OCS':
                    result, output = validateAssignedOcsLab(lab, row.ptversion)
                    if not result:
                        redirect(URL('lab', 'error', vars=dict(error = output)))

                labrow.update_record(
                    labuser=row.labuser,
                    datefrom=row.datefrom,
                    dateto=row.dateto,
                    extno=row.extno,
                    ptversion=row.ptversion,
                    spa=row.spa,
                    dbtype=row.dbtype,
                    ndbversion=row.ndbversion or 'NA',
                    release=row.release,
                    testtype=row.testtype,
                    customerdata=row.customerdata,
                    featureid=row.featureid,
                    manager=row.manager,
                    free='no',
                    mate=row.mate,
                    email=row.email,
                    ss7=row.ss7
                )
            elif labrow['labtype'] == 'KVM eSM' or labrow['labtype'] == 'Openstack-ESM':

                labrow.update_record(
                    labuser=row.labuser,
                    datefrom=row.datefrom,
                    dateto=row.dateto,
                    extno=row.extno,
                    ptversion=row.ptversion,
                    spa='NA',
                    dbtype='NA',
                    ndbversion='NA',
                    release=row.release,
                    testtype='NA',
                    customerdata='NA',
                    featureid='NA',
                    manager=row.manager,
                    free='no',
                    ha=row.ha,
                    email=row.email,
                    ss7='NA'
                )
        
            row.update_record(status='going')

            xlabs = ','.join(labs) 
            ndbpath = row.ndbversion or 'NA'
            logger.debug('lab.py >> closekvm: add a task into lab_install queue for {}'.format(xlabs))

            rec = {
                'labtype': labrow['labtype'],
                'labname': xlabs, 
                'ptversion': labrow['ptversion'], 
                'ss7': labrow['ss7'], 
                'ndbpath': ndbpath,
                'testtype': labrow['testtype'],
                'trid': row['id'],
                'installtype': 'NEW'
            } 
            with open("/tmp/task.json", "w") as outfile:
                json.dump(rec, outfile)

            # subprocess.call('/opt/kafka/bin/kafka-console-producer.sh --broker-list {}:9092 --topic lab_install < /tmp/task.json'.format(kafkaServer), shell=True)
            if labrow['labtype'] == 'KVM ATCA' or labrow['labtype'] == 'Openstack-OCS':
                subprocess.call("nohup /home/ainet/web2py/applications/spadm/pyscripts/mcasinstall.py {0} {1} {2} {3} {4} {5} NEW > /tmp/log_{0}.log 2>&1 &".format(xlabs, labrow['ptversion'], labrow['ss7'], ndbpath, 'DFT', row['id']), shell=True)
            else:
                subprocess.call("nohup /home/ainet/web2py/applications/spadm/pyscripts/esminstall.py {0} {1} {2} NEW > /tmp/log_{0}.log 2>&1 &".format(xlabs, labrow['ptversion'], row['id']), shell=True)
                
    
    else:
        row2 = db(db.emailtosendusr.kvmticketid == int(request.vars['id'])).select().first()
        if row2:
            send_kvmlab(row2['labname'], row.labtype, row.email, row.labuser)
        else:
            print('No record found in emailtosendusr')

        row.update_record(status='closed', clsdate=nowstr, spenttime=request.vars['spenttime'], tktor=user)
        
    return redirect(URL('lab', 'ticketadmin'))

#
#@auth.requires_login()
#def kvmlabadmin():
#    import json
#    qry = db.executesql('select labname,labuser,datefrom,dateto,extno,ptversion,dbtype,ndbversion,spa,release,ss7,testtype,customerdata,featureid,manager,labtype,free,ha,mate,email from kvmlabusage;')
#    data_list = []
#    k_l = ['labname','labuser','datefrom','dateto','extno','ptversion','dbtype','ndbversion','spa','release','ss7','testtype','customerdata','featureid','manager','labtype','free','ha','mate','email']
#    for i in qry:
#        i_l = list(tuple(i))
#        if i_l[2]:
#            i_l[2] = datetime.date.strftime( i_l[2],'%Y-%m-%d')
#        if  i_l[3]:
#            i_l[3] = datetime.date.strftime(i_l[3], '%Y-%m-%d')
#        i_d = {k:v for (k, v) in zip(k_l, i_l)}
#        data_list.append(i_d)
#    ajax_back = {
#                'data': data_list
#                }
#    with open('applications/spadm/static/ajax.json', 'w') as ajax_f:
#        ajax_f.write(json.dumps(ajax_back))
#    return dict()
#

@auth.requires_login()
def labsupport():
    return dict()

@auth.requires_login()
def view():
    try:
        user = session.auth['user']['cil']
    except:
        user = session.token['cil']

    rows_kvmticket = db((db.kvmticket.labuser==user) & (db.kvmticket.valid != 'dirty')).select(
        db.kvmticket.id,
        db.kvmticket.ptversion,
        db.kvmticket.release,
        db.kvmticket.labtype,
        db.kvmticket.dbtype,
        db.kvmticket.ndbversion,
        db.kvmticket.status,
        db.kvmticket.credate,
        db.kvmticket.clsdate,
        db.kvmticket.ss7,
        db.kvmticket.mate,
        db.kvmticket.number,
        db.kvmticket.matewith,
        db.kvmticket.ha,
        db.kvmticket.hawith
    )

    rows_trticket = db((db.trticket.labuser==user) & (db.trticket.valid != 'dirty')).select(
        db.trticket.id,
        db.trticket.title,
        db.trticket.ticketcmt,
        db.trticket.tickettype,
        db.trticket.credate,
        db.trticket.clsdate,
        db.trticket.status
    )

    return dict(kvm_rows = rows_kvmticket, tr_rows=rows_trticket)

def search():
    return dict()

@auth.requires_login()
def report():
    response.view = 'lab/reportbymanager.html'
    return dict()

@auth.requires_login()
def admin():
    return dict()

@auth.requires_login()
def kvmatca():
    manager = db().select(db.managerinfo.manager)
    with open('applications/spadm/static/lab/rel.json', 'r') as f:
        release = json.loads(f.read())
    with open('applications/spadm/static/lab/ndb.json', 'r') as f1:
        ndbs = json.loads(f1.read())
    with open('applications/spadm/static/lab/pt.json', 'r') as f2:
        ptv = json.loads(f2.read())
    with open('applications/spadm/static/lab/custom.json', 'r') as f3:
        custom = json.loads(f3.read())
    
    ptversion = ptv[release[0]]
    ptx = ptversion[0][:3]
    ndbs = ndbs[ptx]
    ndbversion = ndbs.keys()
    ndbversion.sort()
    ndbversion.reverse()
    
    labType = request.vars['labtype']
    if labType is None:
        labType = 'KVM-ATCA'

    return dict(release=release, ndbs=ndbs, ndbversion=ndbversion, ptversion=ptversion, manager=manager, custom=custom, labtype=labType)

@auth.requires_login()
def kvmesm():
    manager = db().select(db.managerinfo.manager)
    #release = db().select(db.releaseptmap.release)
    #esm = db().select(db.releaseptmap.esm, distinct=True)
    #return dict(manager = manager, release = release, esm = esm)
    return dict(manager = manager, labtype=request.vars['labtype'])

@auth.requires_login()
def labsupportview():
    row = db(db.trticket.id == int(request.vars['id'])).select().first()
    comment_l = row['ticketcmt']
    return dict(comment_l = comment_l, id=request.vars['id'], title=request.vars['title'])

@auth.requires_login()
def addcomment():
    try:
        user = session.auth['user']['cil']
    except:
        user = session.token['cil']

    now = datetime.datetime.now()
    nowstr = now.strftime('%Y-%m-%d %H:%M:%S')
    row = db(db.trticket.id == int(request.vars['id'])).select().first()
    row['ticketcmt'].append('{0}#{1}#{2}'.format(request.vars['comment'],nowstr,user))
    row.update_record(ticketcmt=row['ticketcmt'])
    cmtlist = row['ticketcmt'][-1].split('#')
    message = '''<html>
    <p style="font-family:arial;color:black;font-size:18px;">{0}</p>
    <p style="font-family:arial;color:black;font-size:14px;">Your ticket has a latest response, which is updated by {1} at {2}. <br>The latest reponse shown as below:<br>
    <p style="font-family:arial;color:blue;font-size:18px;"> {3}</p>
    <p style="font-family:arial;color:black;font-size:14px;">The complete info, please refer to this link: http://bjvm26.int.net.nokia.com:8090/spadm/lab/labsupportview?id={4}8&title={5}
    </p>
    <p style="font-family:arial;color:black;font-size:18px;">BR,</p>
    <br>
    </p>
    </html>'''.format(row['labuser'], cmtlist[-1], cmtlist[-2], cmtlist[-3],str(row['id']), row['title'])
    mail.send(row['email'], row['tickettype'], message)
    redirect(URL('lab', 'labsupportview', vars=dict(id=request.vars['id'], title=request.vars['title'])))

@auth.requires_login()
def labsupport():
    try:
        user = session.auth['user']['cil']
    except:
        user = session.token['cil']

    import json
    qry = db.executesql("select id, labuser, tickettype, title from trticket where status != 'closed' and labuser = '{}';".format(user))
    data_list = []
    k_l = ['id', 'user', 'type', 'title']
    for i in qry:
        i_l = list(tuple(i))
        i_d = {k:v for (k, v) in zip(k_l, i_l)}
        i_d['details'] = 'View'
        data_list.append(i_d)
    
    ajax_back = { 'data': data_list }
    with open('applications/spadm/static/labsupportajax.json', 'w') as ajax_f:
        ajax_f.write(json.dumps(ajax_back))
    return dict()
    
@auth.requires_login()
def kvmticket():
    now = datetime.datetime.now()
    try:
        user = session.auth['user']['cil']
    except:
        user = session.token['cil']

    try:
        crtmail = session.auth['user']['email']
    except:
        crtmail = session.token['email']
    
    nowstr = now.strftime('%Y-%m-%d %H:%M:%S')

    if not request.vars['mate']:
        mate_value = 'no'
    else:
        mate_value = request.vars['mate']
        
    if not request.vars['ha']:
        ha_value = 'no'
    else:
        ha_value = request.vars['ha']
    
    labType = request.vars['labtype']
    logger.debug('lab.py >> kvmticket: handle {} installation request'.format(labType))

    if labType.startswith('KVM'):
        labType = labType.replace('-', ' ')
    
    if labType == 'KVM ATCA' or labType == 'Openstack-OCS':
        if not request.vars['datefrom'] and not request.vars['dateto']:
            error = 'Date is required'
            redirect(URL('lab', 'error', vars=dict(error = error)))
        else:
            start = datetime.datetime.strptime(request.vars['datefrom'], '%Y-%m-%d')
            end = datetime.datetime.strptime(request.vars['dateto'], '%Y-%m-%d')
            delta = end - start
            if delta.days < 0 or delta.days > 60:
                error = 'Wrong dates are input. The end date should be later than the start date and duration should be less than 60 days!'
                redirect(URL('lab', 'error', vars=dict(error = error)))

        if not request.vars['extno']:
            error = 'Ext No. is required'
            redirect(URL('lab', 'error', vars=dict(error = error)))
        if not request.vars['featureid']:
            error = 'Feature ID is required'
            redirect(URL('lab', 'error', vars=dict(error = error)))
        if not request.vars['ptversion']:
            error = 'PT Version is required'
            redirect(URL('lab', 'error', vars=dict(error = error)))
        if request.vars['dbtype'] == 'NDB' and not request.vars['ndbversion']:
            error = 'NDB Version is required'
            redirect(URL('lab', 'error', vars=dict(error = error)))
        if not request.vars['release']:
            error = 'SurePay Release is required'
            redirect(URL('lab', 'error', vars=dict(error = error)))
            
        if request.vars['dbtype'] == 'NDB': 
            ndbVersion = request.vars['ndbversion']
        else:
            ndbVersion = 'NA'            
            
        db.kvmticket.insert(
            labuser = user,
            email = session.auth['user']['email'],
            ss7 = request.vars['ss7'],
            datefrom = request.vars['datefrom'],
            dateto =request.vars['dateto'],
            extno = request.vars['extno'],
            ptversion = request.vars['ptversion'],
            dbtype = request.vars['dbtype'],
            ndbversion = ndbVersion,
            spa = request.vars['spa'],
            release = request.vars['release'],
            testtype = request.vars['testtype'],
            customerdata = request.vars['customerdata'],
            featureid = request.vars['featureid'],
            manager = request.vars['manager'],
            labtype = labType,
            status = 'opened',
            credate = nowstr,
            number = request.vars['number'],
            mate = mate_value,
            matewith = request.vars['matewith']
        )

    elif labType == 'KVM eSM' or labType == 'Openstack-ESM':
        if not request.vars['datefrom']:
            error = 'Date is required'
            redirect(URL('lab', 'error', vars=dict(error = error)))
        if not request.vars['dateto']:
            error = 'Date is required'
            redirect(URL('lab', 'error', vars=dict(error = error)))
        if not request.vars['extno']:
            error = 'Ext No. is required'
            redirect(URL('lab', 'error', vars=dict(error = error)))
        if not request.vars['ptversion']:
            error = 'PT Version is required'
            redirect(URL('lab', 'error', vars=dict(error = error)))
        if not request.vars['release']:
            error = 'SurePay Release is required'
            redirect(URL('lab', 'error', vars=dict(error = error)))

        db.kvmticket.insert(
            labuser = user,
            email = session.auth['user']['email'],
            datefrom = request.vars['datefrom'],
            dateto = request.vars['dateto'],
            extno = request.vars['extno'],
            ptversion = request.vars['ptversion'],
            dbtype = '',
            ndbversion = 'NA',
            spa = '',
            release = request.vars['release'],
            testtype = '',
            customerdata = '',
            featureid = '',
            manager = request.vars['manager'],
            labtype = labType,
            status = 'opened',
            credate = nowstr,
            number = request.vars['number'],
            ha = ha_value,
            hawith = request.vars['hawith']
        )
    
    db.commit()

    row = db(db.kvmticket.labuser == user).select(db.kvmticket.id, orderby=~db.kvmticket.id).first()    
    logger.debug('lab.py >> kvmticket: just created the ticket {}'.format(row['id']))
    #
    #send_notification(labType, crtmail, user)    
    #
    #autoAllocateLab = False #True
    #if autoAllocateLab:
    #
    #if labType == 'Openstack-OCS' and request.vars['ptversion'].startswith('6.'):
    #    rec = {
    #        'labtype': labType,
    #        'labname': 'not_assigned', 
    #        'ptversion': request.vars['ptversion'], 
    #        'ss7': request.vars['ss7'], 
    #        'ndbpath': ndbVersion,
    #        'testtype': request.vars['testtype'],
    #        'trid': row['id'],
    #        'installtype': 'NEW'
    #    } 
    #    with open("/tmp/request.json", "w") as outfile:
    #        json.dump(rec, outfile)
    #
    #    subprocess.call('/opt/kafka/bin/kafka-console-producer.sh --broker-list {}:9092 --topic lab_request < /tmp/request.json'.format(kafkaServer), shell=True)
    #
    return redirect(URL('lab', 'view'))

'''
@auth.requires_login()
def trticket():
    now = datetime.datetime.now()
    try:
        user = session.auth['user']['cil']
    except:
        user = session.token['cil']
    try:
        crtmail = session.auth['user']['cil']
    except:
        crtmail = session.token['cil']
    nowstr = now.strftime('%Y-%m-%d %H:%M:%S')
    db.trticket.insert(labuser=user,
                        ticketcmt=request.vars['trcomment'],
                        tickettype=request.vars['tickettype'],
                        status='opened',
                        credate=nowstr
                        )
    db.commit()
    return redirect(URL('lab', 'view'))
'''

def datasource():
    import json
    qry = db.executesql('select labname,datefrom,dateto,extno,ptversion,spa,release,ss7,testtype,customerdata,featureid,manager,labtype,free,email from kvmlabusage;')
    record_items = len(qry)
    data_list = []
    k_l = ['labname','datefrom','dateto','extno','ptversion','spa','release','ss7','testtype','customerdata','featureid','manager','labtype','free','email']
    for i in qry:
        i_l = list(tuple(i))
        if i_l[1]:
            i_l[1] = datetime.date.strftime(i_l[1], '%Y-%m-%d')
            i_l[2] = datetime.date.strftime(i_l[2], '%Y-%m-%d')
        i_d = {k:v for (k, v) in zip(k_l, i_l)}
        data_list.append(i_d)
    ajax_back = { 'draw': 3, 'dir': 'desc', 'recordsTotal': record_items, 'recordsFiltered': record_items, 'data': data_list }
    return json.dumps(ajax_back)

@auth.requires_membership('admin')
def kvmlabadmin():
    grid = SQLFORM.grid(db.kvmlabusage, exportclasses = dict(
        csv_with_hidden_cols = False,
        xml = False,
        html = False,
        tsv_with_hidden_cols = False,
        tsv = False),
        paginate = 50)
    grid_title = 'KVM Lab Usage Admin'
    response.view = 'lab/labadminview.html'
    return locals()

def errkvm():
    err = request.vars['error']
    return dict(err = err)

def errreal():
    err = request.vars['error']
    return dict(err = err)

def erreprs():
    err = request.vars['error']
    return dict(err = err)

@auth.requires_login()
def allkvm():
    return dict()

@auth.requires_login()
def allreal():
    return dict()

@auth.requires_login()
def eprsmgts():
    return dict()

def labsupportajax():
    if request.vars['errn']:
        if not request.vars['title'] or not request.vars['comment']:
            error = 'title or comment is required'
            redirect(URL('lab', request.vars['errn'], vars=dict(error = error)))
        else:
            subject_name = request.vars['subtype']
            title = request.vars['title']
            comment = request.vars['comment']
            tid = int_trt(subject_name, title, comment)
            send_notification(subject_name, tid[1], tid[2])
            redirect(URL('lab', 'labsupport'))

@auth.requires_membership('admin')
def ticketowner():
    grid = SQLFORM.grid(db.ticketowner, exportclasses = dict(
        csv_with_hidden_cols = False,
        xml = False,
        html = False,
        tsv_with_hidden_cols = False,
        tsv = False),
        paginate = 20)
    grid_title = 'Ticket Owner Admin'
    response.view = 'lab/labadminview.html'
    return locals()

@auth.requires_membership('admin')
def reallab():
    grid = SQLFORM.grid(db.reallab, exportclasses = dict(
        csv_with_hidden_cols = False,
        xml = False,
        html = False,
        tsv_with_hidden_cols = False,
        tsv = False),
        paginate = 10)
    grid_title = 'Real Lab Admin'
    response.view = 'lab/labadminview.html'
    return locals()

@auth.requires_membership('admin')
def managerinfo():
    grid = SQLFORM.grid(db.managerinfo, exportclasses = dict(
        csv_with_hidden_cols = False,
        xml = False,
        html = False,
        tsv_with_hidden_cols = False,
        tsv = False),
        paginate = 10)
    grid_title = 'Manager Information'
    response.view = 'lab/labadminview.html'
    return locals()

@auth.requires_membership('admin')
def labuserinfo():
    grid = SQLFORM.grid(db.labuser, exportclasses = dict(
        csv_with_hidden_cols = False,
        xml = False,
        html = False,
        tsv_with_hidden_cols = False,
        tsv = False),
        paginate = 10)
    grid_title = 'Lab User Information'
    response.view = 'lab/labadminview.html'
    return locals()
    
def send_notification(tickettype, crtmail, starter): 
    recipient = 'yunchao.gao.ext@nokia.com'    # row['email']
    owner = 'Gao, Yunchao'                        # row['owner']
#
#    message = '''{0}:
#    You have an {1} ticket to resolve at http://bjvm26.int.net.nokia.com:8090/spadm/lab/ticketadmin.
#    This email is generated by the system. Please do not reply directly.
#    Ticket Sys'''.format(owner, tickettype)
#    
    crt_message = '''{0}:
    You have created an {1} ticket. We will resolve it as soon as possible.
    If you have any problem, please feel free to contact the lab admin:
    {2}: {3}
    Ticket Sys'''.format(starter, tickettype, owner, recipient)
    
#    mail.send(recipient, tickettype, message)
    mail.send(crtmail, tickettype, crt_message)

def send_kvmlab(kvmlab, labtype, email, user):
    cc_mail = 'yunchao.gao.ext@nokia.com'
    
    if labtype == 'KVM ATCA':
        for lab in kvmlab:
            lab_row = db(db.labinfo.hostname == lab.upper().rstrip('ABCD')).select().first()
            if 'A' in lab.upper().lstrip('ABCD'):
                pilot_float_public_ip = lab_row['envip1']
                io_float_public_ip = lab_row['envip2']
                pilot_float_private_ip = '192.168.122.4'
                io_float_private_ip = '192.168.122.7'
                message_body = message_body + '''<p style="font-family:arial;color:black;font-size:18px;">{0}:</p><table width="400" border="1" cellpadding="4" cellspacing="0" bordercolor="#000000" style="font-family:arial;color:black;font-size:18px;"><tr><td width='150'>pilot_float_public_ip</td><td width='150'>{1}</td></tr>
                <tr><td width='150'>io_float_public_ip</td><td width='150'>{2}</td></tr>
                <tr><td width='150'>pilot_float_private_ip</td><td width='150'>{3}</td></tr>
                <tr><td width='150'>io_float_private_ip</td><td width='150'>{4}</td></tr></table>'''.format(lab, pilot_float_public_ip, io_float_public_ip, pilot_float_private_ip, io_float_private_ip)
            elif 'B' in lab.upper().lstrip('ABCD'):
                pilot_float_public_ip = lab_row['envip3']
                io_float_public_ip = lab_row['envip4']
                pilot_float_private_ip = '192.168.122.13'
                io_float_private_ip = '192.168.122.16'
                message_body = message_body + '''<p style="font-family:arial;color:black;font-size:18px;">{0}:</p><table width="400" border="1" cellpadding="4" cellspacing="0" bordercolor="#000000" style="font-family:arial;color:black;font-size:18px;"><tr><td width='150'>pilot_float_public_ip</td><td width='150'>{1}</td></tr>
                <tr><td width='150'>io_float_public_ip</td><td width='150'>{2}</td></tr>
                <tr><td width='150'>pilot_float_private_ip</td><td width='150'>{3}</td></tr>
                <tr><td width='150'>io_float_private_ip</td><td width='150'>{4}</td></tr></table>'''.format(lab, pilot_float_public_ip, io_float_public_ip, pilot_float_private_ip, io_float_private_ip)
            elif 'C' in lab.upper().lstrip('ABCD'):
                pilot_float_public_ip = lab_row['envip5']
                io_float_public_ip = lab_row['envip6']
                pilot_float_private_ip_c = '192.168.122.24'
                io_float_private_ip_c = '192.168.122.27'
                message_body = message_body + '''<p style="font-family:arial;color:black;font-size:18px;">{0}:</p><table width="400" border="1" cellpadding="4" cellspacing="0" bordercolor="#000000" style="font-family:arial;color:black;font-size:18px;"><tr><td width='150'>pilot_float_public_ip</td><td width='150'>{1}</td></tr>
                <tr><td width='150'>io_float_public_ip</td><td width='150'>{2}</td></tr>
                <tr><td width='150'>pilot_float_private_ip</td><td width='150'>{3}</td></tr>
                <tr><td width='150'>io_float_private_ip</td><td width='150'>{4}</td></tr></table>'''.format(lab, pilot_float_public_ip, io_float_public_ip, pilot_float_private_ip_c, io_float_private_ip_c)
            elif 'D' in lab.upper().lstrip('ABCD'):
                pilot_float_public_ip = lab_row['envip7']
                io_float_public_ip = lab_row['envip8']
                pilot_float_private_ip_d = '192.168.122.33'
                io_float_private_ip_d = '192.168.122.36'
                message_body = message_body + '''<p style="font-family:arial;color:black;font-size:18px;">{0}:</p><table width="400" border="1" cellpadding="4" cellspacing="0" bordercolor="#000000" style="font-family:arial;color:black;font-size:18px;"><tr><td width='150'>pilot_float_public_ip</td><td width='150'>{1}</td></tr>
                <tr><td width='150'>io_float_public_ip</td><td width='150'>{2}</td></tr>
                <tr><td width='150'>pilot_float_private_ip</td><td width='150'>{3}</td></tr>
                <tr><td width='150'>io_float_private_ip</td><td width='150'>{4}</td></tr></table>'''.format(lab, pilot_float_public_ip, io_float_public_ip, pilot_float_private_ip_d, io_float_private_ip_d)
        
        message = '''<html>
        <p style="font-family:arial;color:black;font-size:20px;">{0}:</p>
        <p style="font-family:arial;color:black;font-size:18px;">Please use the below KVM ATCA:</p>
        {1}
        <br>
        <p style="font-family:arial;color:black;font-size:18px;"> atca user:</p> <table width="200" border="1" cellpadding="4" cellspacing="0" bordercolor="#000000" style="font-family:arial;color:black;font-size:18px;"><tr><th>User</th><th>Password</th></tr>
        <tr style="text-align:center;"><td>ainet</td><td>ainet1</td></tr>
        <tr style="text-align:center;"><td>root</td><td>r00t</td></tr></table>
        <br><br>
        <p style="font-family:arial;color:black;font-size:18px;">
        And please use Pilot Floating public IP to connect this atca.<br><br>

        If you have any problem with KVM ATCA usage, please refer to Engage doc:<br>
        https://engage.alcatel-lucent.com/docs/DOC-162135<br><br>

        Thanks,</p>
        </html>'''.format(user, message_body)
    
    elif labtype == 'KVM eSM':
        for lab in kvmlab:
            lab_row = db(db.labinfo.hostname == lab.upper().rstrip('ABCD')).select().first()
            if 'A' in lab.upper():
                esm_ip = lab_row['envip1']
                message_body = message_body + '''<p style="font-family:arial;color:black;font-size:18px;">{0}:</p><table width="300" border="1" cellpadding="4" cellspacing="0" bordercolor="#000000" style="font-family:arial;color:black;font-size:18px;"><tr><td width='150'>esm_ip</td><td width='150'>{1}</td></tr>
                </table>'''.format(lab, esm_ip)
            elif 'B' in lab.upper():
                esm_ip = lab_row['envip2']
                message_body = message_body + '''<p style="font-family:arial;color:black;font-size:18px;">{0}:</p><table width="300" border="1" cellpadding="4" cellspacing="0" bordercolor="#000000" style="font-family:arial;color:black;font-size:18px;"><tr><td width='150'>esm_ip</td><td width='150'>{1}</td></tr>
                </table>'''.format(lab, esm_ip)
            elif 'C' in lab.upper():
                esm_ip = lab_row['envip3']
                message_body = message_body + '''<p style="font-family:arial;color:black;font-size:18px;">{0}:</p><table width="300" border="1" cellpadding="4" cellspacing="0" bordercolor="#000000" style="font-family:arial;color:black;font-size:18px;"><tr><td width='150'>esm_ip</td><td width='150'>{1}</td></tr>
                </table>'''.format(lab, esm_ip)
            elif 'D' in lab.upper():
                esm_ip = lab_row['envip4']
                message_body = message_body + '''<p style="font-family:arial;color:black;font-size:18px;">{0}:</p><table width="300" border="1" cellpadding="4" cellspacing="0" bordercolor="#000000" style="font-family:arial;color:black;font-size:18px;"><tr><td width='150'>esm_ip</td><td width='150'>{1}</td></tr>
                </table>'''.format(lab, esm_ip)
        message = '''<html><p style="font-family:arial;color:black;font-size:18px;">
        <p style="font-family:arial;color:black;font-size:20px;">{0}:</p>
        <p style="font-family:arial;color:black;font-size:18px;"> Please use the below KVM eSM:
        {1}</p>

        <p style="font-family:arial;color:black;font-size:18px;"> eSM user: </p><table width="300" border="1" cellpadding="4" cellspacing="0" bordercolor="#000000" style="font-family:arial;color:black;font-size:18px;"><tr><th width='100'>User</th><th width='100'>Password</th></tr>
        <tr style="text-align:center;"><td>ainet</td><td>ainet1</td></tr>
        <tr style="text-align:center;"><td>sms</td><td>nsms123</td></tr>
        <tr style="text-align:center;"><td>oraadm</td><td>nsms123</td></tr>
        </table>
        <br><br>
        <p style="font-family:arial;color:black;font-size:18px;">
        And please use this eSM IP to connect this esm.<br><br>

        Thanks,</p>
        </html>'''.format(user, message_body)
    elif labtype == 'Openstack-OCS':
        print('send_kvmlab - case Openstack-OCS')
    elif labtype == 'Openstack-ESM':
        print('send_kvmlab - case Openstack-ESM')
    else:
        print('send_kvmlab - case wrong labtype')
    mail.send(email, labtype, message, cc=[cc_mail])

def getpt():
    pt = db(db.releaseptmap.release == request.vars['release']).select(db.releaseptmap.mcas).first()
    return pt['mcas']

def getptesm():
    pt = db(db.releaseptmap.release == request.vars['release']).select(db.releaseptmap.esm).first()
    return pt['esm']

@request.restful()
def api():
    import ldapuser
    def GET(kvmlab, labtype, user):
        kvmlab = kvmlab.split('_')
        if labtype == 'kvmatca':
            labtype = 'KVM ATCA'
        elif labtype == 'kvmesm':
            labtype = 'KVM eSM'

        user = ' '.join(user.split('_'))
        ld = ldapuser.LdapUser(user)
        email = ld.getusrmail()
        try:
            send_kvmlab(kvmlab, labtype, email, user)
            status = 'success'
        except:
            status = 'failed'
        return dict(status = status)
    return locals()

@auth.requires_login()
def labinfo():
    return dict()

def getLabDetails(lab):
    labrow = db(db.kvmlabusage.labname == lab).select().first()
    return labrow

def getlabinfo():
    labType = request.vars['labtype']
    if labType.startswith('KVM'):
        labType = labType.replace('-', ' ')
    
    ptversion = request.vars['ptversion']
    if ptversion:
        rows = db((db.kvmlabusage.labtype == labType) & (db.kvmlabusage.ptversion.startswith(ptversion))).select(db.kvmlabusage.labname, limitby=(0, 5))
        labs = ','.join([ row['labname'] for row in rows ])
    else:
        if request.vars['lab']:
            labs = request.vars['lab']
        else:
            return json.dumps([{'lab': 'empty'}])
    
    output = []
    if labType == 'KVM ATCA':
        for lab in labs.split(','):
            lab = lab.strip(' ').upper()
            lab_row = db(db.labinfo.hostname == lab.rstrip('ABCD')).select().first()
            if lab_row:
                if   'A' == lab[-1]:
                    entry = {'labtype':labType, 'name':lab.upper(), 'pilot_float_public_ip': lab_row['envip1'], 'io_float_public_ip':lab_row['envip2'], 'pilot_float_private_ip':'192.168.122.4', 'io_float_private_ip':'192.168.122.7'}
                elif 'B' == lab[-1]:
                    entry = {'labtype':labType, 'name':lab.upper(), 'pilot_float_public_ip': lab_row['envip3'], 'io_float_public_ip':lab_row['envip4'], 'pilot_float_private_ip':'192.168.122.13', 'io_float_private_ip':'192.168.122.16'}
                elif 'C' == lab[-1]:
                    entry = {'labtype':labType, 'name':lab.upper(), 'pilot_float_public_ip': lab_row['envip5'], 'io_float_public_ip':lab_row['envip6'], 'pilot_float_private_ip':'192.168.122.22', 'io_float_private_ip':'192.168.122.25'}
                elif 'D' == lab[-1]:
                    entry = {'labtype':labType, 'name':lab.upper(), 'pilot_float_public_ip': lab_row['envip7'], 'io_float_public_ip':lab_row['envip8'], 'pilot_float_private_ip':'192.168.122.31', 'io_float_private_ip':'192.168.122.34'}
                else:
                    entry = {'name':lab.upper(), 'status':'norecord'}
                
                labDetails = getLabDetails(lab)
                if labDetails:
                    entry.update({'ptversion':labDetails['ptversion'], 'ss7':labDetails['ss7'], 'dbtype':labDetails['dbtype'], 'ndbversion':labDetails['ndbversion']})
            else:
                entry = {'name':lab.upper(), 'status':'norecord'}
                
            output.append(entry)

    elif labType == 'KVM eSM':
        for lab in labs.split(','):
            lab = lab.strip(' ').upper()
            lab_row = db(db.labinfo.hostname == lab.rstrip('ABCD')).select().first()
            if lab_row:
                if   'A' == lab[-1]:
                    entry = {'labtype':labType, 'name':lab.upper(), 'esm_ip':lab_row['envip1']}
                elif 'B' == lab[-1]:
                    entry = {'labtype':labType, 'name':lab.upper(), 'esm_ip':lab_row['envip2']}
                elif 'C' == lab[-1]:
                    entry = {'labtype':labType, 'name':lab.upper(), 'esm_ip':lab_row['envip3']}
                elif 'D' == lab[-1]:
                    entry = {'labtype':labType, 'name':lab.upper(), 'esm_ip':lab_row['envip4']}
                else:
                    entry = {'name':lab.upper(), 'status':'norecord'}

                labDetails = getLabDetails(lab)
                if labDetails:
                    entry.update({'ptversion':labDetails['ptversion']})
            else:
                entry = {'name':lab.upper(), 'status':'norecord'}
                
            output.append(entry)
    
    elif labType == 'Openstack-OCS':
        for lab in labs.split(','):
            lab = lab.strip(' ').upper()
            lab_row = db(db.labinfo.hostname == lab).select().first()
            if lab_row:
                entry = {'labtype':labType, 'name':lab.upper(), 'pilot_float_public_ip':lab_row['envip1']}
                labDetails = getLabDetails(lab)           
                if labDetails:
                    entry.update({'ptversion':labDetails['ptversion'], 'ss7':labDetails['ss7'], 'dbtype':labDetails['dbtype'], 'ndbversion':labDetails['ndbversion']})
            else:
                entry = {'name':lab.upper(), 'status':'norecord'}
                                        
            output.append(entry)

    elif labType == 'Openstack-ESM':
        for lab in labs.split(','):
            lab = lab.strip(' ').upper()
            lab_row = db(db.labinfo.hostname == lab).select().first()
            if lab_row:
                entry = {'labtype':labType, 'name':lab.upper(), 'esm_ip':lab_row['envip1']}
                labDetails = getLabDetails(lab)
                if labDetails:
                    entry.update({'ptversion':labDetails['ptversion']})
            else:
                entry = {'name':lab.upper(), 'status':'norecord'}
            
            output.append(entry)
                            
    return json.dumps(output)

@auth.requires_membership('admin')
def expired_reminder():
    now = datetime.datetime.now()
    current_date = now.strftime('%Y-%m-%d')
    
    lab_rows = db((db.kvmlabusage.email != '' ) & (db.kvmlabusage.free == 'no') & (db.kvmlabusage.dateto <= current_date)).select()
    for lab_row in lab_rows:
        mail.send(lab_row.email, subject='{0} expired'.format(lab_row.labname), 
            message='Hi, {0} have expired on {1}, please extend or return it on spadm website.\n\nThanks'.format(lab_row.labname, lab_row.dateto))
    
    return redirect(URL('lab', 'ticketadmin'))

@auth.requires_membership('admin')
def reportbymanager():
    return dict()

@auth.requires_membership('admin')
def reportbyroles():
    return dict()

@auth.requires_membership('admin')
def reportbyvmtype():
    return dict()

@auth.requires_membership('admin')
def reportbyrelease():
    return dict()

@auth.requires_membership('admin')
def reportbyusage():
    return dict()

@auth.requires_membership('admin')
def reportbyspa():
    return dict()

@auth.requires_membership('admin')
def reportutbyrelease():
    return dict()

@auth.requires_membership('admin')
def reportutbyteam():
    return dict()

def reportbymanagerajax():
    legend_dict = db().select(db.kvmlabusage.manager, distinct = True)
    legend =list(set( [item['manager'].upper() for item in legend_dict if item['manager'] is not None]))
    series = [{'value': db(db.kvmlabusage.manager.upper() == item.upper()).count(), 'name': item}  for item in legend]
    return json.dumps({'series':series, 'legend':legend})

def reportbyrolesajax():
    legend_dict = db().select(db.kvmlabusage.testtype, distinct = True)
    legend =list(set( [item['testtype'].upper() for item in legend_dict if item['testtype'] is not None]))
    series = [{'value': db(db.kvmlabusage.testtype.upper() == item.upper()).count(), 'name': item} for item in legend]
    return json.dumps({'series':series, 'legend':legend})

def reportbyvmtypeajax():
    legend_dict = db().select(db.kvmlabusage.labtype, distinct = True)
    legend =list(set( [item['labtype'].upper() for item in legend_dict if item['labtype'] is not None]))
    series = [{'value': db(db.kvmlabusage.labtype.upper() == item.upper()).count(), 'name': item}  for item in legend]
    return json.dumps({'series':series, 'legend':legend})

def reportbyreleaseajax():
    legend_dict = db().select(db.kvmlabusage.release, distinct = True)
    legend =list(set( [item['release'].upper() for item in legend_dict if item['release'] is not None]))
    series = [db(db.kvmlabusage.release.upper() == item.upper()).count()  for item in legend]
    return json.dumps({'series':series, 'legend':legend})

def reportbyusageajax():
    legend_dict = db().select(db.kvmlabusage.free, distinct = True)
    legend =list(set( [item['free'].upper() for item in legend_dict if item['free'] is not None]))
    series = [{'value': db(db.kvmlabusage.free.upper() == item.upper()).count(), 'name': item} for item in legend]
    return json.dumps({'series':series, 'legend':legend})

def reportbyspaajax():
    legend_dict = db().select(db.kvmlabusage.spa, distinct = True)
    legend =list(set( [item['spa'].upper() for item in legend_dict if item['spa'] is not None]))
    series = [db(db.kvmlabusage.spa.upper() == item.upper()).count()  for item in legend]
    return json.dumps({'series':series, 'legend':legend})
