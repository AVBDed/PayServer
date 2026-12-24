SET TERM ^ ;

create procedure GET_DATA_RATES (
    ACTUAL_ONLY D_INTEGER)
returns (
    ID D_INTEGER,
    DATA_OF D_DATE,
    RATES_ID D_INTEGER,
    RATE_MEAN D_VARCHAR80,
    RATE_SORT_ID D_INTEGER,
    RATE_SORT D_VARCHAR80,
    RATE_SUM D_NUMERIC,
    CO_FINANCING D_NUMERIC,
    STATUS_RATE D_VARCHAR80,
    STATUS_ID D_INTEGER,
    COMMENT D_VARCHAR80)
as
declare variable MAXDATE D_DATE;
BEGIN
    FOR
        SELECT
            tt.ID, tt.CREATEDATE, tt.RATES_ID, tt.DR_NAME, tt.RATES_SORT_ID, tt.DRS_NAME, tt.AMOUNT, tt.CO_FINANCING, tt.COMMENT, tt.MAXDATE
            FROM (
                SELECT
                    rr.ID, rr.RATES_ID, DR.NAME AS DR_NAME, rr.RATES_SORT_ID, DRS.NAME AS DRS_NAME, rr.AMOUNT, rr.CO_FINANCING, rr.COMMENT,
                    rr.CREATEDATE, MAX(rr.CREATEDATE) OVER(PARTITION BY rr.RATES_ID, rr.RATES_SORT_ID) AS MAXDATE
                    FROM RATES rr
                         LEFT JOIN DICT_RATES DR ON DR.ID=rr.RATES_ID
                         LEFT JOIN DICT_RATE_SORT DRS ON DRS.ID=rr.RATES_SORT_ID
            ) tt
            WHERE (tt.CREATEDATE=tt.MAXDATE or 0=:ACTUAL_ONLY)
            INTO :ID, :DATA_OF, :RATES_ID, :RATE_MEAN, :RATE_SORT_ID, :RATE_SORT, :RATE_SUM, :CO_FINANCING, :COMMENT, :MAXDATE
    DO BEGIN
        STATUS_ID = 1;
        IF (DATA_OF=MAXDATE)
            THEN STATUS_RATE = 'Актуальный';
            ELSE
            BEGIN
                STATUS_RATE = 'Архив';
                STATUS_ID = 2;
            END

        SUSPEND;
    END
END^

SET TERM ; ^

/* Существующие привилегии на эту процедуру */

GRANT EXECUTE ON PROCEDURE GET_DATA_RATES TO SYSDBA;