# -*- coding: utf-8 -*-
__author__ = 'zhangyanzhi'

db.define_table('search_cr_cache',
                Field('crs_key', 'string'),
                Field('cached_crs', 'json'),
                Field('cached_timestamp', 'integer'),
                migrate=False
)

response.left_sidemenu = [
    (T('Sumary'), False, URL('qa', 'index'), [], []),
    (T('CR Search'), False, URL('qa', 'search_crs'), [], []),
    (T('Report'), False, URL('qa', 'report'), [], [])
]

export_classes = dict(csv_with_hidden_cols=False,html=False, tsv_with_hidden_cols=False)
upload_folder = 'applications/qa/uploads'