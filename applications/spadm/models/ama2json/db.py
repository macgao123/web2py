# -*- coding: utf-8 -*-
__author__ = 'zhangyanzhi'

#define table ama_layout
db.define_table('ama_layout',
                Field('seq_num', 'integer'),
                Field('structure_code', 'integer'),
                Field('field_length', 'integer'),
                Field('field_type', 'integer'),
                Field('field_name', 'string'),
                migrate=False
)
db.ama_layout.seq_num.requires = IS_NOT_IN_DB(db(db.ama_layout.structure_code == request.vars.structure_code), db.ama_layout.seq_num)
db.ama_layout.id.writable = False
db.ama_layout.id.readable = False
db.ama_layout.table_keys = Field.Virtual('table_keys', lambda row: ['seq_num', 'structure_code'], 'list:string')
db.ama_layout.table_keys.readable = False

#define table convert_rule
db.define_table('convert_rule',
                Field('ama_type', 'integer'),
                Field('field_name', 'list:string'),
                Field('field_def', 'json'),
                migrate=False
)
db.convert_rule.field_name.requires = IS_NOT_IN_DB(db(db.convert_rule.ama_type == request.vars.ama_type), db.convert_rule.field_name)
db.convert_rule.id.writable = False
db.convert_rule.id.readable = False
db.convert_rule.table_keys = Field.Virtual('table_keys', lambda row: ['ama_type', 'field_name'], 'list:string')
db.convert_rule.table_keys.readable = False

response.left_sidemenu = [
    (T('Conversion'), False, URL(f='index'), [], []),
    (T('Convert Rule'), False, URL(f='convert_rule'), [], []),
    (T('AMA Layout'), False, URL(f='ama_layout'), [], [])
]

export_classes = dict(csv_with_hidden_cols=False,html=False, tsv_with_hidden_cols=False)
upload_folder = 'applications/spadm/uploads'