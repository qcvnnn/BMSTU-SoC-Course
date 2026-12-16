"""Official variant rule: MD5 of year-group-student-kursovik."""
import hashlib
seed='2026-ИУ5-51Б-24-kursovik'
h=int(hashlib.md5(seed.encode('utf-8')).hexdigest(),16)
if __name__=='__main__':
    print(seed)
    print('Grade 3:',h%25+1,'Grade 4:',h//100%25+1,'Grade 5:',h//10000%30+1)
