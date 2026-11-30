SET TERM ^ ;

CREATE OR ALTER PROCEDURE SAVE_RATE(
    AID            D_INTEGER,
    ADATA_RATE     D_DATE,
    ARATES_ID      D_INTEGER,
    ARATES_SORT_ID  D_INTEGER,
    ARATE_SUM      D_NUMERIC,
    ACOMMENT       D_VARCHAR80,
    SAVE_AS_NEW    D_INTEGER    -- 1 - сохранять как новый, 0 - существующий
)
RETURNS(
    RES_CODE D_INTEGER,  -- 0 - успешно
                         -- 1 - ошибка, попытка записать под существующим ID другой тариф
    MSG      D_VARCHAR150 -- сообщение об ошибке

)
AS
DECLARE VARIABLE ID_FOUNDED D_INTEGER;
DECLARE VARIABLE NEW_ID D_INTEGER;
--DECLARE VARIABLE ERROR_MSG D_VARCHAR80;
BEGIN
    RES_CODE = 0;
    MSG = '';

    ID_FOUNDED = 0;
    SELECT rr.ID
        FROM RATES rr
                   LEFT JOIN DICT_RATES DR ON DR.ID=rr.RATES_ID
                   LEFT JOIN DICT_RATE_SORT DRS ON DRS.ID=rr.RATES_SORT_ID
        WHERE
            rr.CREATEDATE=:ADATA_RATE AND rr.RATES_ID=:ARATES_ID AND
            rr.RATES_SORT_ID=:ARATES_SORT_ID AND rr.ID<>:AID
        INTO :ID_FOUNDED;

    IF (ID_FOUNDED>0) THEN
    BEGIN
        RES_CODE = 1;
        MSG = 'ошибка сохранения';
        SUSPEND;
        EXIT;
    END

    if (SAVE_AS_NEW = 1) THEN
    BEGIN
        NEW_ID = GEN_ID(GEN_RATES, 1);
        INSERT INTO RATES (ID, RATES_ID, RATES_SORT_ID, CREATEDATE, AMOUNT, COMMENT)
        VALUES (:NEW_ID, :ARATES_ID, :ARATES_SORT_ID, :ADATA_RATE, :ARATE_SUM, :ACOMMENT);
    END
    ELSE
    UPDATE RATES
        SET
            CREATEDATE    = :ADATA_RATE,
            RATES_ID      = :ARATES_ID,
            RATES_SORT_ID = :ARATES_SORT_ID,
            AMOUNT        = :ARATE_SUM,
            COMMENT       = :ACOMMENT
        WHERE ID = :AID;

    SUSPEND;
END
^

SET TERM ; ^

/* Следующие операторы GRANT сгенерированы автоматически */

GRANT SELECT,INSERT,UPDATE ON RATES TO PROCEDURE SAVE_RATE;
GRANT SELECT ON DICT_RATES TO PROCEDURE SAVE_RATE;
GRANT SELECT ON DICT_RATE_SORT TO PROCEDURE SAVE_RATE;

/* Существующие привилегии на эту процедуру */

GRANT EXECUTE ON PROCEDURE SAVE_RATE TO SYSDBA;