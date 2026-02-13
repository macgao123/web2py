# -*- coding: utf-8 -*-

exp_msg_template = '''
<html>
    <p style="font-family:arial;color:black;font-size:18px;"> Hi, {1}
	<br><br>
    Your labs as the below list is expired or to be expired. If you do not need it anymore, please return it back for other usage.
    <br><br>

    <table width="600" border="1" cellpadding="4" cellspacing="0" bordercolor="#000000"><tr><th>Lab Name</th><th>Lab User</th><th>Date From</th><th>Date To</th></tr>
        <tr align="center"><td>{0}</td><td>{1}</td><td>{2}</td><td>{3}</td></tr>
    </table></p>

    <p style="font-family:arial;color:red;font-size:18px;">Notice: This email is sent by service account, Please do not reply directly!</p>
    <p style="font-family:arial;color:black;font-size:18px;">Any problem, please contact Richard Zhang <br><br>
    Thanks,<br><p>
    <p style="font-family:arial;color:black;font-size:20px;">Ticket Sys</p>
</html>
'''
def write_to_file(fname="/tmp/scheduler.out", content="(no content)"):
     f = open(fname, "a")
     f.write("executed at {}. \n".format(now))
     f.write(content)
     f.close() 

def exp_kvm_nfy():
    import datetime, time
    now = datetime.datetime.now()
    time.sleep(15)
    f = open("/tmp/scheduler.out", "a")
    f.write("executed at {}. \n".format(now))
    f.close()

def exp_kvm_nfy_task():
    import datetime
    labrows = db.executesql('select labname, labuser, datefrom, dateto, email, manager from kvmlabusage')
    #
    #owner = db(db.ticketowner.tickettype == 'kvm atca').select()
    #
    #if not owner:
    #    cc_mail = 'yunchao.gao@nokia-sbell.com'
    #else:
    #    cc_mail = owner.email
    #
    now = datetime.date.today()
    for i in labrows:
        # manager_email = db(db.managerinfo.manager == i[5]).select().email
        if (i[3] - now).days <= 3:
            message = exp_msg_template.format(i[0],i[1],i[2],i[3])
            #mail.send(i[4], 'Your labs have expired or are to be expired in 3 days ...', message=exp_msg_template.format(i[0],i[1],i[2],i[3]), cc=['yunchao.gao@nokia-sbell.com'])
            write_to_file("/tmp/scheduler.out", message)
#           
#from gluon.scheduler import Scheduler
#myscheduler = Scheduler(db)
# ??? Attention: max_empty_runs must be set to >= 7; or the scheduler will be in a mess. 
#myscheduler.queue_task('exp_kvm_nfy', repeats = 0, period = 600, max_empty_runs = 10)
#
