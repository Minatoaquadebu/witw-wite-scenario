"""Identity shared by the scenario, saved campaign and native scope guards."""
VERSION='v0.9.67'
TITLE='000 WITW+WITE v0.9.67 Patch'
TITLES=(TITLE,TITLE+' AS')
def campaign_title(case,suffix=''):
    if case!='43F' or suffix not in ('',' AS'):raise ValueError('Only this 43F patch campaign is supported.')
    return TITLE+suffix

