create user able with password 'tea-test' createdb;
create database able owner able;
create user only_tls with password 'tea-test';
create user plain_text with password 'tea-test';
set password_encryption = 'md5';
create user plain_md5 with password 'tea-test';
