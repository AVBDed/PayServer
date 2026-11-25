SET TERM ^ ;

create procedure GET_DATA_RATES (
    ACTUAL_ONLY D_INTEGER)
returns (
    ID          D_INTEGER,
    DATA_OF     D_DATE,
    RATE_MEAN   D_VARCHAR80,
    RATE_SORT   D_VARCHAR80,
    RATE_SUM    D_NUMERIC,
    STATUS_RATE D_VARCHAR80,
    STATUS_ID   D_INTEGER,
    COMMENT     D_VARCHAR80
)
as
declare variable MAXDATE D_DATE;
BEGIN
    FOR
        SELECT
            tt.ID, tt.CREATEDATE, tt.DR_NAME, tt.DRS_NAME, tt.AMOUNT, tt.COMMENT, tt.MAXDATE
            FROM (
                SELECT
                    rr.ID, DR.NAME AS DR_NAME, DRS.NAME AS DRS_NAME, rr.AMOUNT, rr.COMMENT,
                    rr.CREATEDATE, MAX(rr.CREATEDATE) OVER(PARTITION BY rr.RATES_ID, rr.RATES_SORT_ID) AS MAXDATE
                    FROM RATES rr
                         LEFT JOIN DICT_RATES DR ON DR.ID=rr.RATES_ID
                         LEFT JOIN DICT_RATE_SORT DRS ON DRS.ID=rr.RATES_SORT_ID
            ) tt
            WHERE (tt.CREATEDATE=tt.MAXDATE or 0=:ACTUAL_ONLY)
            INTO :ID, :DATA_OF, :RATE_MEAN, :RATE_SORT, :RATE_SUM, :COMMENT, :MAXDATE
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

GRANT EXECUTE ON PROCEDURE GET_DATA_RATES TO SYSDBA;
