create table amadef_tbl (
    id          uuid    primary key,
    ama_type    integer not null,
    field_name  text[],
    field_def   jsonb
);
