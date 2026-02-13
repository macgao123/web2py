import datetime, time
from email.mime.text import MIMEText
import smtplib

exp_msg_template = '''Hi, {1}

One of your labs is expired or to be expired. You can either release or extend it.
    Lab Name:       {0}
    Date From:      {2}
    Date To:        {3} 

This email was sent by the system. No need to reply.

    Ticket Sys
'''

def is_valid_email(email):
    if email and email.endswith('@nokia-sbell.com'): 
        return True
    else:
        return False

def exp_kvm_nfy_task():
    labrows = db(db.kvmlabusage.free == 'no').select(
        db.kvmlabusage.labname, 
        db.kvmlabusage.labuser, 
        db.kvmlabusage.datefrom,
        db.kvmlabusage.dateto, 
        db.kvmlabusage.email
    )
    
    now = datetime.date.today()
    for i in labrows:
        if not is_valid_email(i['email']):
            logger.debug("overwrite the invalid mail - %s" % i['email'])
            i['email'] = 'error@nokia-sbell.com'

        if not i['labname'].startswith('CHSP'):
            if i['dateto'] and (i['dateto'] - now).days <= 3:
                if i['email'] == 'xue_yuan.zhang@nokia-sbell.com':
                    logger.info("send expire email for %s" % i['labname'])
                    msg_body = exp_msg_template.format(i['labname'], i['labuser'], i['datefrom'], i['dateto'])
                    mail.send(i['email'], 'Lab expire notification', message=msg_body)

while True:
    exp_kvm_nfy_task()
    time.sleep(300)