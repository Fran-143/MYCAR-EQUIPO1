--
-- PostgreSQL database dump
--

\restrict cOQbLng87GW8b5yRNo6pPA8DtgMPZ15Zm0bqdgB1ZDb1mvt088bfzIOOj6FnmPn

-- Dumped from database version 18.6 (ac70818)
-- Dumped by pg_dump version 18.6

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: mycar; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA mycar;


--
-- Name: calcular_estado_alerta(character varying, date, date, integer, integer, integer); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.calcular_estado_alerta(p_criterio character varying, p_objetivo_fecha date, p_hoy date, p_objetivo_km integer, p_intervalo integer, p_km integer) RETURNS character varying
    LANGUAGE plpgsql IMMUTABLE
    AS $$
DECLARE s_fecha VARCHAR; s_km VARCHAR;
BEGIN
 IF p_criterio='POR_TIEMPO' THEN RETURN mycar.estado_por_tiempo(p_objetivo_fecha,p_hoy); END IF;
 IF p_criterio='POR_KILOMETRAJE' THEN RETURN mycar.estado_por_km(p_objetivo_km,p_intervalo,p_km); END IF;
 IF p_criterio<>'AMBOS' THEN RAISE EXCEPTION 'Criterio desconocido'; END IF;
 s_fecha:=mycar.estado_por_tiempo(p_objetivo_fecha,p_hoy);
 s_km:=mycar.estado_por_km(p_objetivo_km,p_intervalo,p_km);
 IF mycar.prioridad_estado_alerta(s_fecha)>=mycar.prioridad_estado_alerta(s_km) THEN RETURN s_fecha; END IF;
 RETURN s_km;
END $$;


--
-- Name: estado_por_km(integer, integer, integer); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.estado_por_km(p_objetivo integer, p_intervalo integer, p_valor integer) RETURNS character varying
    LANGUAGE sql IMMUTABLE
    AS $$
 SELECT CASE WHEN 10::BIGINT*(p_valor::BIGINT-p_objetivo::BIGINT)>=p_intervalo::BIGINT AND p_valor>=p_objetivo THEN 'VENCIDA'
             WHEN p_valor>=p_objetivo THEN 'PENDIENTE'
             WHEN 10::BIGINT*(p_objetivo::BIGINT-p_valor::BIGINT)<=p_intervalo::BIGINT THEN 'PROXIMA'
             ELSE 'PROGRAMADA' END::VARCHAR;
$$;


--
-- Name: estado_por_tiempo(date, date); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.estado_por_tiempo(p_objetivo date, p_hoy date) RETURNS character varying
    LANGUAGE sql IMMUTABLE
    AS $$
 SELECT CASE WHEN p_hoy>=p_objetivo+15 THEN 'VENCIDA'
             WHEN p_hoy>=p_objetivo-7 THEN 'PENDIENTE'
             WHEN p_hoy>=p_objetivo-30 THEN 'PROXIMA'
             ELSE 'PROGRAMADA' END::VARCHAR;
$$;


--
-- Name: normalizar_servicio_otro(text); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.normalizar_servicio_otro(p_texto text) RETURNS text
    LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
    SET search_path TO 'pg_catalog'
    AS $_$
 WITH mapa AS (SELECT $casefold$ {"A":"a","B":"b","C":"c","D":"d","E":"e","F":"f","G":"g","H":"h","I":"i","J":"j","K":"k","L":"l","M":"m","N":"n","O":"o","P":"p","Q":"q","R":"r","S":"s","T":"t","U":"u","V":"v","W":"w","X":"x","Y":"y","Z":"z","µ":"μ","À":"à","Á":"á","Â":"â","Ã":"ã","Ä":"ä","Å":"å","Æ":"æ","Ç":"ç","È":"è","É":"é","Ê":"ê","Ë":"ë","Ì":"ì","Í":"í","Î":"î","Ï":"ï","Ð":"ð","Ñ":"ñ","Ò":"ò","Ó":"ó","Ô":"ô","Õ":"õ","Ö":"ö","Ø":"ø","Ù":"ù","Ú":"ú","Û":"û","Ü":"ü","Ý":"ý","Þ":"þ","ß":"ss","Ā":"ā","Ă":"ă","Ą":"ą","Ć":"ć","Ĉ":"ĉ","Ċ":"ċ","Č":"č","Ď":"ď","Đ":"đ","Ē":"ē","Ĕ":"ĕ","Ė":"ė","Ę":"ę","Ě":"ě","Ĝ":"ĝ","Ğ":"ğ","Ġ":"ġ","Ģ":"ģ","Ĥ":"ĥ","Ħ":"ħ","Ĩ":"ĩ","Ī":"ī","Ĭ":"ĭ","Į":"į","İ":"i̇","Ĳ":"ĳ","Ĵ":"ĵ","Ķ":"ķ","Ĺ":"ĺ","Ļ":"ļ","Ľ":"ľ","Ŀ":"ŀ","Ł":"ł","Ń":"ń","Ņ":"ņ","Ň":"ň","ŉ":"ʼn","Ŋ":"ŋ","Ō":"ō","Ŏ":"ŏ","Ő":"ő","Œ":"œ","Ŕ":"ŕ","Ŗ":"ŗ","Ř":"ř","Ś":"ś","Ŝ":"ŝ","Ş":"ş","Š":"š","Ţ":"ţ","Ť":"ť","Ŧ":"ŧ","Ũ":"ũ","Ū":"ū","Ŭ":"ŭ","Ů":"ů","Ű":"ű","Ų":"ų","Ŵ":"ŵ","Ŷ":"ŷ","Ÿ":"ÿ","Ź":"ź","Ż":"ż","Ž":"ž","ſ":"s","Ɓ":"ɓ","Ƃ":"ƃ","Ƅ":"ƅ","Ɔ":"ɔ","Ƈ":"ƈ","Ɖ":"ɖ","Ɗ":"ɗ","Ƌ":"ƌ","Ǝ":"ǝ","Ə":"ə","Ɛ":"ɛ","Ƒ":"ƒ","Ɠ":"ɠ","Ɣ":"ɣ","Ɩ":"ɩ","Ɨ":"ɨ","Ƙ":"ƙ","Ɯ":"ɯ","Ɲ":"ɲ","Ɵ":"ɵ","Ơ":"ơ","Ƣ":"ƣ","Ƥ":"ƥ","Ʀ":"ʀ","Ƨ":"ƨ","Ʃ":"ʃ","Ƭ":"ƭ","Ʈ":"ʈ","Ư":"ư","Ʊ":"ʊ","Ʋ":"ʋ","Ƴ":"ƴ","Ƶ":"ƶ","Ʒ":"ʒ","Ƹ":"ƹ","Ƽ":"ƽ","Ǆ":"ǆ","ǅ":"ǆ","Ǉ":"ǉ","ǈ":"ǉ","Ǌ":"ǌ","ǋ":"ǌ","Ǎ":"ǎ","Ǐ":"ǐ","Ǒ":"ǒ","Ǔ":"ǔ","Ǖ":"ǖ","Ǘ":"ǘ","Ǚ":"ǚ","Ǜ":"ǜ","Ǟ":"ǟ","Ǡ":"ǡ","Ǣ":"ǣ","Ǥ":"ǥ","Ǧ":"ǧ","Ǩ":"ǩ","Ǫ":"ǫ","Ǭ":"ǭ","Ǯ":"ǯ","ǰ":"ǰ","Ǳ":"ǳ","ǲ":"ǳ","Ǵ":"ǵ","Ƕ":"ƕ","Ƿ":"ƿ","Ǹ":"ǹ","Ǻ":"ǻ","Ǽ":"ǽ","Ǿ":"ǿ","Ȁ":"ȁ","Ȃ":"ȃ","Ȅ":"ȅ","Ȇ":"ȇ","Ȉ":"ȉ","Ȋ":"ȋ","Ȍ":"ȍ","Ȏ":"ȏ","Ȑ":"ȑ","Ȓ":"ȓ","Ȕ":"ȕ","Ȗ":"ȗ","Ș":"ș","Ț":"ț","Ȝ":"ȝ","Ȟ":"ȟ","Ƞ":"ƞ","Ȣ":"ȣ","Ȥ":"ȥ","Ȧ":"ȧ","Ȩ":"ȩ","Ȫ":"ȫ","Ȭ":"ȭ","Ȯ":"ȯ","Ȱ":"ȱ","Ȳ":"ȳ","Ⱥ":"ⱥ","Ȼ":"ȼ","Ƚ":"ƚ","Ⱦ":"ⱦ","Ɂ":"ɂ","Ƀ":"ƀ","Ʉ":"ʉ","Ʌ":"ʌ","Ɇ":"ɇ","Ɉ":"ɉ","Ɋ":"ɋ","Ɍ":"ɍ","Ɏ":"ɏ","ͅ":"ι","Ͱ":"ͱ","Ͳ":"ͳ","Ͷ":"ͷ","Ϳ":"ϳ","Ά":"ά","Έ":"έ","Ή":"ή","Ί":"ί","Ό":"ό","Ύ":"ύ","Ώ":"ώ","ΐ":"ΐ","Α":"α","Β":"β","Γ":"γ","Δ":"δ","Ε":"ε","Ζ":"ζ","Η":"η","Θ":"θ","Ι":"ι","Κ":"κ","Λ":"λ","Μ":"μ","Ν":"ν","Ξ":"ξ","Ο":"ο","Π":"π","Ρ":"ρ","Σ":"σ","Τ":"τ","Υ":"υ","Φ":"φ","Χ":"χ","Ψ":"ψ","Ω":"ω","Ϊ":"ϊ","Ϋ":"ϋ","ΰ":"ΰ","ς":"σ","Ϗ":"ϗ","ϐ":"β","ϑ":"θ","ϕ":"φ","ϖ":"π","Ϙ":"ϙ","Ϛ":"ϛ","Ϝ":"ϝ","Ϟ":"ϟ","Ϡ":"ϡ","Ϣ":"ϣ","Ϥ":"ϥ","Ϧ":"ϧ","Ϩ":"ϩ","Ϫ":"ϫ","Ϭ":"ϭ","Ϯ":"ϯ","ϰ":"κ","ϱ":"ρ","ϴ":"θ","ϵ":"ε","Ϸ":"ϸ","Ϲ":"ϲ","Ϻ":"ϻ","Ͻ":"ͻ","Ͼ":"ͼ","Ͽ":"ͽ","Ѐ":"ѐ","Ё":"ё","Ђ":"ђ","Ѓ":"ѓ","Є":"є","Ѕ":"ѕ","І":"і","Ї":"ї","Ј":"ј","Љ":"љ","Њ":"њ","Ћ":"ћ","Ќ":"ќ","Ѝ":"ѝ","Ў":"ў","Џ":"џ","А":"а","Б":"б","В":"в","Г":"г","Д":"д","Е":"е","Ж":"ж","З":"з","И":"и","Й":"й","К":"к","Л":"л","М":"м","Н":"н","О":"о","П":"п","Р":"р","С":"с","Т":"т","У":"у","Ф":"ф","Х":"х","Ц":"ц","Ч":"ч","Ш":"ш","Щ":"щ","Ъ":"ъ","Ы":"ы","Ь":"ь","Э":"э","Ю":"ю","Я":"я","Ѡ":"ѡ","Ѣ":"ѣ","Ѥ":"ѥ","Ѧ":"ѧ","Ѩ":"ѩ","Ѫ":"ѫ","Ѭ":"ѭ","Ѯ":"ѯ","Ѱ":"ѱ","Ѳ":"ѳ","Ѵ":"ѵ","Ѷ":"ѷ","Ѹ":"ѹ","Ѻ":"ѻ","Ѽ":"ѽ","Ѿ":"ѿ","Ҁ":"ҁ","Ҋ":"ҋ","Ҍ":"ҍ","Ҏ":"ҏ","Ґ":"ґ","Ғ":"ғ","Ҕ":"ҕ","Җ":"җ","Ҙ":"ҙ","Қ":"қ","Ҝ":"ҝ","Ҟ":"ҟ","Ҡ":"ҡ","Ң":"ң","Ҥ":"ҥ","Ҧ":"ҧ","Ҩ":"ҩ","Ҫ":"ҫ","Ҭ":"ҭ","Ү":"ү","Ұ":"ұ","Ҳ":"ҳ","Ҵ":"ҵ","Ҷ":"ҷ","Ҹ":"ҹ","Һ":"һ","Ҽ":"ҽ","Ҿ":"ҿ","Ӏ":"ӏ","Ӂ":"ӂ","Ӄ":"ӄ","Ӆ":"ӆ","Ӈ":"ӈ","Ӊ":"ӊ","Ӌ":"ӌ","Ӎ":"ӎ","Ӑ":"ӑ","Ӓ":"ӓ","Ӕ":"ӕ","Ӗ":"ӗ","Ә":"ә","Ӛ":"ӛ","Ӝ":"ӝ","Ӟ":"ӟ","Ӡ":"ӡ","Ӣ":"ӣ","Ӥ":"ӥ","Ӧ":"ӧ","Ө":"ө","Ӫ":"ӫ","Ӭ":"ӭ","Ӯ":"ӯ","Ӱ":"ӱ","Ӳ":"ӳ","Ӵ":"ӵ","Ӷ":"ӷ","Ӹ":"ӹ","Ӻ":"ӻ","Ӽ":"ӽ","Ӿ":"ӿ","Ԁ":"ԁ","Ԃ":"ԃ","Ԅ":"ԅ","Ԇ":"ԇ","Ԉ":"ԉ","Ԋ":"ԋ","Ԍ":"ԍ","Ԏ":"ԏ","Ԑ":"ԑ","Ԓ":"ԓ","Ԕ":"ԕ","Ԗ":"ԗ","Ԙ":"ԙ","Ԛ":"ԛ","Ԝ":"ԝ","Ԟ":"ԟ","Ԡ":"ԡ","Ԣ":"ԣ","Ԥ":"ԥ","Ԧ":"ԧ","Ԩ":"ԩ","Ԫ":"ԫ","Ԭ":"ԭ","Ԯ":"ԯ","Ա":"ա","Բ":"բ","Գ":"գ","Դ":"դ","Ե":"ե","Զ":"զ","Է":"է","Ը":"ը","Թ":"թ","Ժ":"ժ","Ի":"ի","Լ":"լ","Խ":"խ","Ծ":"ծ","Կ":"կ","Հ":"հ","Ձ":"ձ","Ղ":"ղ","Ճ":"ճ","Մ":"մ","Յ":"յ","Ն":"ն","Շ":"շ","Ո":"ո","Չ":"չ","Պ":"պ","Ջ":"ջ","Ռ":"ռ","Ս":"ս","Վ":"վ","Տ":"տ","Ր":"ր","Ց":"ց","Ւ":"ւ","Փ":"փ","Ք":"ք","Օ":"օ","Ֆ":"ֆ","և":"եւ","Ⴀ":"ⴀ","Ⴁ":"ⴁ","Ⴂ":"ⴂ","Ⴃ":"ⴃ","Ⴄ":"ⴄ","Ⴅ":"ⴅ","Ⴆ":"ⴆ","Ⴇ":"ⴇ","Ⴈ":"ⴈ","Ⴉ":"ⴉ","Ⴊ":"ⴊ","Ⴋ":"ⴋ","Ⴌ":"ⴌ","Ⴍ":"ⴍ","Ⴎ":"ⴎ","Ⴏ":"ⴏ","Ⴐ":"ⴐ","Ⴑ":"ⴑ","Ⴒ":"ⴒ","Ⴓ":"ⴓ","Ⴔ":"ⴔ","Ⴕ":"ⴕ","Ⴖ":"ⴖ","Ⴗ":"ⴗ","Ⴘ":"ⴘ","Ⴙ":"ⴙ","Ⴚ":"ⴚ","Ⴛ":"ⴛ","Ⴜ":"ⴜ","Ⴝ":"ⴝ","Ⴞ":"ⴞ","Ⴟ":"ⴟ","Ⴠ":"ⴠ","Ⴡ":"ⴡ","Ⴢ":"ⴢ","Ⴣ":"ⴣ","Ⴤ":"ⴤ","Ⴥ":"ⴥ","Ⴧ":"ⴧ","Ⴭ":"ⴭ","ᏸ":"Ᏸ","ᏹ":"Ᏹ","ᏺ":"Ᏺ","ᏻ":"Ᏻ","ᏼ":"Ᏼ","ᏽ":"Ᏽ","ᲀ":"в","ᲁ":"д","ᲂ":"о","ᲃ":"с","ᲄ":"т","ᲅ":"т","ᲆ":"ъ","ᲇ":"ѣ","ᲈ":"ꙋ","Ა":"ა","Ბ":"ბ","Გ":"გ","Დ":"დ","Ე":"ე","Ვ":"ვ","Ზ":"ზ","Თ":"თ","Ი":"ი","Კ":"კ","Ლ":"ლ","Მ":"მ","Ნ":"ნ","Ო":"ო","Პ":"პ","Ჟ":"ჟ","Რ":"რ","Ს":"ს","Ტ":"ტ","Უ":"უ","Ფ":"ფ","Ქ":"ქ","Ღ":"ღ","Ყ":"ყ","Შ":"შ","Ჩ":"ჩ","Ც":"ც","Ძ":"ძ","Წ":"წ","Ჭ":"ჭ","Ხ":"ხ","Ჯ":"ჯ","Ჰ":"ჰ","Ჱ":"ჱ","Ჲ":"ჲ","Ჳ":"ჳ","Ჴ":"ჴ","Ჵ":"ჵ","Ჶ":"ჶ","Ჷ":"ჷ","Ჸ":"ჸ","Ჹ":"ჹ","Ჺ":"ჺ","Ჽ":"ჽ","Ჾ":"ჾ","Ჿ":"ჿ","Ḁ":"ḁ","Ḃ":"ḃ","Ḅ":"ḅ","Ḇ":"ḇ","Ḉ":"ḉ","Ḋ":"ḋ","Ḍ":"ḍ","Ḏ":"ḏ","Ḑ":"ḑ","Ḓ":"ḓ","Ḕ":"ḕ","Ḗ":"ḗ","Ḙ":"ḙ","Ḛ":"ḛ","Ḝ":"ḝ","Ḟ":"ḟ","Ḡ":"ḡ","Ḣ":"ḣ","Ḥ":"ḥ","Ḧ":"ḧ","Ḩ":"ḩ","Ḫ":"ḫ","Ḭ":"ḭ","Ḯ":"ḯ","Ḱ":"ḱ","Ḳ":"ḳ","Ḵ":"ḵ","Ḷ":"ḷ","Ḹ":"ḹ","Ḻ":"ḻ","Ḽ":"ḽ","Ḿ":"ḿ","Ṁ":"ṁ","Ṃ":"ṃ","Ṅ":"ṅ","Ṇ":"ṇ","Ṉ":"ṉ","Ṋ":"ṋ","Ṍ":"ṍ","Ṏ":"ṏ","Ṑ":"ṑ","Ṓ":"ṓ","Ṕ":"ṕ","Ṗ":"ṗ","Ṙ":"ṙ","Ṛ":"ṛ","Ṝ":"ṝ","Ṟ":"ṟ","Ṡ":"ṡ","Ṣ":"ṣ","Ṥ":"ṥ","Ṧ":"ṧ","Ṩ":"ṩ","Ṫ":"ṫ","Ṭ":"ṭ","Ṯ":"ṯ","Ṱ":"ṱ","Ṳ":"ṳ","Ṵ":"ṵ","Ṷ":"ṷ","Ṹ":"ṹ","Ṻ":"ṻ","Ṽ":"ṽ","Ṿ":"ṿ","Ẁ":"ẁ","Ẃ":"ẃ","Ẅ":"ẅ","Ẇ":"ẇ","Ẉ":"ẉ","Ẋ":"ẋ","Ẍ":"ẍ","Ẏ":"ẏ","Ẑ":"ẑ","Ẓ":"ẓ","Ẕ":"ẕ","ẖ":"ẖ","ẗ":"ẗ","ẘ":"ẘ","ẙ":"ẙ","ẚ":"aʾ","ẛ":"ṡ","ẞ":"ss","Ạ":"ạ","Ả":"ả","Ấ":"ấ","Ầ":"ầ","Ẩ":"ẩ","Ẫ":"ẫ","Ậ":"ậ","Ắ":"ắ","Ằ":"ằ","Ẳ":"ẳ","Ẵ":"ẵ","Ặ":"ặ","Ẹ":"ẹ","Ẻ":"ẻ","Ẽ":"ẽ","Ế":"ế","Ề":"ề","Ể":"ể","Ễ":"ễ","Ệ":"ệ","Ỉ":"ỉ","Ị":"ị","Ọ":"ọ","Ỏ":"ỏ","Ố":"ố","Ồ":"ồ","Ổ":"ổ","Ỗ":"ỗ","Ộ":"ộ","Ớ":"ớ","Ờ":"ờ","Ở":"ở","Ỡ":"ỡ","Ợ":"ợ","Ụ":"ụ","Ủ":"ủ","Ứ":"ứ","Ừ":"ừ","Ử":"ử","Ữ":"ữ","Ự":"ự","Ỳ":"ỳ","Ỵ":"ỵ","Ỷ":"ỷ","Ỹ":"ỹ","Ỻ":"ỻ","Ỽ":"ỽ","Ỿ":"ỿ","Ἀ":"ἀ","Ἁ":"ἁ","Ἂ":"ἂ","Ἃ":"ἃ","Ἄ":"ἄ","Ἅ":"ἅ","Ἆ":"ἆ","Ἇ":"ἇ","Ἐ":"ἐ","Ἑ":"ἑ","Ἒ":"ἒ","Ἓ":"ἓ","Ἔ":"ἔ","Ἕ":"ἕ","Ἠ":"ἠ","Ἡ":"ἡ","Ἢ":"ἢ","Ἣ":"ἣ","Ἤ":"ἤ","Ἥ":"ἥ","Ἦ":"ἦ","Ἧ":"ἧ","Ἰ":"ἰ","Ἱ":"ἱ","Ἲ":"ἲ","Ἳ":"ἳ","Ἴ":"ἴ","Ἵ":"ἵ","Ἶ":"ἶ","Ἷ":"ἷ","Ὀ":"ὀ","Ὁ":"ὁ","Ὂ":"ὂ","Ὃ":"ὃ","Ὄ":"ὄ","Ὅ":"ὅ","ὐ":"ὐ","ὒ":"ὒ","ὔ":"ὔ","ὖ":"ὖ","Ὑ":"ὑ","Ὓ":"ὓ","Ὕ":"ὕ","Ὗ":"ὗ","Ὠ":"ὠ","Ὡ":"ὡ","Ὢ":"ὢ","Ὣ":"ὣ","Ὤ":"ὤ","Ὥ":"ὥ","Ὦ":"ὦ","Ὧ":"ὧ","ᾀ":"ἀι","ᾁ":"ἁι","ᾂ":"ἂι","ᾃ":"ἃι","ᾄ":"ἄι","ᾅ":"ἅι","ᾆ":"ἆι","ᾇ":"ἇι","ᾈ":"ἀι","ᾉ":"ἁι","ᾊ":"ἂι","ᾋ":"ἃι","ᾌ":"ἄι","ᾍ":"ἅι","ᾎ":"ἆι","ᾏ":"ἇι","ᾐ":"ἠι","ᾑ":"ἡι","ᾒ":"ἢι","ᾓ":"ἣι","ᾔ":"ἤι","ᾕ":"ἥι","ᾖ":"ἦι","ᾗ":"ἧι","ᾘ":"ἠι","ᾙ":"ἡι","ᾚ":"ἢι","ᾛ":"ἣι","ᾜ":"ἤι","ᾝ":"ἥι","ᾞ":"ἦι","ᾟ":"ἧι","ᾠ":"ὠι","ᾡ":"ὡι","ᾢ":"ὢι","ᾣ":"ὣι","ᾤ":"ὤι","ᾥ":"ὥι","ᾦ":"ὦι","ᾧ":"ὧι","ᾨ":"ὠι","ᾩ":"ὡι","ᾪ":"ὢι","ᾫ":"ὣι","ᾬ":"ὤι","ᾭ":"ὥι","ᾮ":"ὦι","ᾯ":"ὧι","ᾲ":"ὰι","ᾳ":"αι","ᾴ":"άι","ᾶ":"ᾶ","ᾷ":"ᾶι","Ᾰ":"ᾰ","Ᾱ":"ᾱ","Ὰ":"ὰ","Ά":"ά","ᾼ":"αι","ι":"ι","ῂ":"ὴι","ῃ":"ηι","ῄ":"ήι","ῆ":"ῆ","ῇ":"ῆι","Ὲ":"ὲ","Έ":"έ","Ὴ":"ὴ","Ή":"ή","ῌ":"ηι","ῒ":"ῒ","ΐ":"ΐ","ῖ":"ῖ","ῗ":"ῗ","Ῐ":"ῐ","Ῑ":"ῑ","Ὶ":"ὶ","Ί":"ί","ῢ":"ῢ","ΰ":"ΰ","ῤ":"ῤ","ῦ":"ῦ","ῧ":"ῧ","Ῠ":"ῠ","Ῡ":"ῡ","Ὺ":"ὺ","Ύ":"ύ","Ῥ":"ῥ","ῲ":"ὼι","ῳ":"ωι","ῴ":"ώι","ῶ":"ῶ","ῷ":"ῶι","Ὸ":"ὸ","Ό":"ό","Ὼ":"ὼ","Ώ":"ώ","ῼ":"ωι","Ω":"ω","K":"k","Å":"å","Ⅎ":"ⅎ","Ⅰ":"ⅰ","Ⅱ":"ⅱ","Ⅲ":"ⅲ","Ⅳ":"ⅳ","Ⅴ":"ⅴ","Ⅵ":"ⅵ","Ⅶ":"ⅶ","Ⅷ":"ⅷ","Ⅸ":"ⅸ","Ⅹ":"ⅹ","Ⅺ":"ⅺ","Ⅻ":"ⅻ","Ⅼ":"ⅼ","Ⅽ":"ⅽ","Ⅾ":"ⅾ","Ⅿ":"ⅿ","Ↄ":"ↄ","Ⓐ":"ⓐ","Ⓑ":"ⓑ","Ⓒ":"ⓒ","Ⓓ":"ⓓ","Ⓔ":"ⓔ","Ⓕ":"ⓕ","Ⓖ":"ⓖ","Ⓗ":"ⓗ","Ⓘ":"ⓘ","Ⓙ":"ⓙ","Ⓚ":"ⓚ","Ⓛ":"ⓛ","Ⓜ":"ⓜ","Ⓝ":"ⓝ","Ⓞ":"ⓞ","Ⓟ":"ⓟ","Ⓠ":"ⓠ","Ⓡ":"ⓡ","Ⓢ":"ⓢ","Ⓣ":"ⓣ","Ⓤ":"ⓤ","Ⓥ":"ⓥ","Ⓦ":"ⓦ","Ⓧ":"ⓧ","Ⓨ":"ⓨ","Ⓩ":"ⓩ","Ⰰ":"ⰰ","Ⰱ":"ⰱ","Ⰲ":"ⰲ","Ⰳ":"ⰳ","Ⰴ":"ⰴ","Ⰵ":"ⰵ","Ⰶ":"ⰶ","Ⰷ":"ⰷ","Ⰸ":"ⰸ","Ⰹ":"ⰹ","Ⰺ":"ⰺ","Ⰻ":"ⰻ","Ⰼ":"ⰼ","Ⰽ":"ⰽ","Ⰾ":"ⰾ","Ⰿ":"ⰿ","Ⱀ":"ⱀ","Ⱁ":"ⱁ","Ⱂ":"ⱂ","Ⱃ":"ⱃ","Ⱄ":"ⱄ","Ⱅ":"ⱅ","Ⱆ":"ⱆ","Ⱇ":"ⱇ","Ⱈ":"ⱈ","Ⱉ":"ⱉ","Ⱊ":"ⱊ","Ⱋ":"ⱋ","Ⱌ":"ⱌ","Ⱍ":"ⱍ","Ⱎ":"ⱎ","Ⱏ":"ⱏ","Ⱐ":"ⱐ","Ⱑ":"ⱑ","Ⱒ":"ⱒ","Ⱓ":"ⱓ","Ⱔ":"ⱔ","Ⱕ":"ⱕ","Ⱖ":"ⱖ","Ⱗ":"ⱗ","Ⱘ":"ⱘ","Ⱙ":"ⱙ","Ⱚ":"ⱚ","Ⱛ":"ⱛ","Ⱜ":"ⱜ","Ⱝ":"ⱝ","Ⱞ":"ⱞ","Ⱟ":"ⱟ","Ⱡ":"ⱡ","Ɫ":"ɫ","Ᵽ":"ᵽ","Ɽ":"ɽ","Ⱨ":"ⱨ","Ⱪ":"ⱪ","Ⱬ":"ⱬ","Ɑ":"ɑ","Ɱ":"ɱ","Ɐ":"ɐ","Ɒ":"ɒ","Ⱳ":"ⱳ","Ⱶ":"ⱶ","Ȿ":"ȿ","Ɀ":"ɀ","Ⲁ":"ⲁ","Ⲃ":"ⲃ","Ⲅ":"ⲅ","Ⲇ":"ⲇ","Ⲉ":"ⲉ","Ⲋ":"ⲋ","Ⲍ":"ⲍ","Ⲏ":"ⲏ","Ⲑ":"ⲑ","Ⲓ":"ⲓ","Ⲕ":"ⲕ","Ⲗ":"ⲗ","Ⲙ":"ⲙ","Ⲛ":"ⲛ","Ⲝ":"ⲝ","Ⲟ":"ⲟ","Ⲡ":"ⲡ","Ⲣ":"ⲣ","Ⲥ":"ⲥ","Ⲧ":"ⲧ","Ⲩ":"ⲩ","Ⲫ":"ⲫ","Ⲭ":"ⲭ","Ⲯ":"ⲯ","Ⲱ":"ⲱ","Ⲳ":"ⲳ","Ⲵ":"ⲵ","Ⲷ":"ⲷ","Ⲹ":"ⲹ","Ⲻ":"ⲻ","Ⲽ":"ⲽ","Ⲿ":"ⲿ","Ⳁ":"ⳁ","Ⳃ":"ⳃ","Ⳅ":"ⳅ","Ⳇ":"ⳇ","Ⳉ":"ⳉ","Ⳋ":"ⳋ","Ⳍ":"ⳍ","Ⳏ":"ⳏ","Ⳑ":"ⳑ","Ⳓ":"ⳓ","Ⳕ":"ⳕ","Ⳗ":"ⳗ","Ⳙ":"ⳙ","Ⳛ":"ⳛ","Ⳝ":"ⳝ","Ⳟ":"ⳟ","Ⳡ":"ⳡ","Ⳣ":"ⳣ","Ⳬ":"ⳬ","Ⳮ":"ⳮ","Ⳳ":"ⳳ","Ꙁ":"ꙁ","Ꙃ":"ꙃ","Ꙅ":"ꙅ","Ꙇ":"ꙇ","Ꙉ":"ꙉ","Ꙋ":"ꙋ","Ꙍ":"ꙍ","Ꙏ":"ꙏ","Ꙑ":"ꙑ","Ꙓ":"ꙓ","Ꙕ":"ꙕ","Ꙗ":"ꙗ","Ꙙ":"ꙙ","Ꙛ":"ꙛ","Ꙝ":"ꙝ","Ꙟ":"ꙟ","Ꙡ":"ꙡ","Ꙣ":"ꙣ","Ꙥ":"ꙥ","Ꙧ":"ꙧ","Ꙩ":"ꙩ","Ꙫ":"ꙫ","Ꙭ":"ꙭ","Ꚁ":"ꚁ","Ꚃ":"ꚃ","Ꚅ":"ꚅ","Ꚇ":"ꚇ","Ꚉ":"ꚉ","Ꚋ":"ꚋ","Ꚍ":"ꚍ","Ꚏ":"ꚏ","Ꚑ":"ꚑ","Ꚓ":"ꚓ","Ꚕ":"ꚕ","Ꚗ":"ꚗ","Ꚙ":"ꚙ","Ꚛ":"ꚛ","Ꜣ":"ꜣ","Ꜥ":"ꜥ","Ꜧ":"ꜧ","Ꜩ":"ꜩ","Ꜫ":"ꜫ","Ꜭ":"ꜭ","Ꜯ":"ꜯ","Ꜳ":"ꜳ","Ꜵ":"ꜵ","Ꜷ":"ꜷ","Ꜹ":"ꜹ","Ꜻ":"ꜻ","Ꜽ":"ꜽ","Ꜿ":"ꜿ","Ꝁ":"ꝁ","Ꝃ":"ꝃ","Ꝅ":"ꝅ","Ꝇ":"ꝇ","Ꝉ":"ꝉ","Ꝋ":"ꝋ","Ꝍ":"ꝍ","Ꝏ":"ꝏ","Ꝑ":"ꝑ","Ꝓ":"ꝓ","Ꝕ":"ꝕ","Ꝗ":"ꝗ","Ꝙ":"ꝙ","Ꝛ":"ꝛ","Ꝝ":"ꝝ","Ꝟ":"ꝟ","Ꝡ":"ꝡ","Ꝣ":"ꝣ","Ꝥ":"ꝥ","Ꝧ":"ꝧ","Ꝩ":"ꝩ","Ꝫ":"ꝫ","Ꝭ":"ꝭ","Ꝯ":"ꝯ","Ꝺ":"ꝺ","Ꝼ":"ꝼ","Ᵹ":"ᵹ","Ꝿ":"ꝿ","Ꞁ":"ꞁ","Ꞃ":"ꞃ","Ꞅ":"ꞅ","Ꞇ":"ꞇ","Ꞌ":"ꞌ","Ɥ":"ɥ","Ꞑ":"ꞑ","Ꞓ":"ꞓ","Ꞗ":"ꞗ","Ꞙ":"ꞙ","Ꞛ":"ꞛ","Ꞝ":"ꞝ","Ꞟ":"ꞟ","Ꞡ":"ꞡ","Ꞣ":"ꞣ","Ꞥ":"ꞥ","Ꞧ":"ꞧ","Ꞩ":"ꞩ","Ɦ":"ɦ","Ɜ":"ɜ","Ɡ":"ɡ","Ɬ":"ɬ","Ɪ":"ɪ","Ʞ":"ʞ","Ʇ":"ʇ","Ʝ":"ʝ","Ꭓ":"ꭓ","Ꞵ":"ꞵ","Ꞷ":"ꞷ","Ꞹ":"ꞹ","Ꞻ":"ꞻ","Ꞽ":"ꞽ","Ꞿ":"ꞿ","Ꟁ":"ꟁ","Ꟃ":"ꟃ","Ꞔ":"ꞔ","Ʂ":"ʂ","Ᶎ":"ᶎ","Ꟈ":"ꟈ","Ꟊ":"ꟊ","Ꟑ":"ꟑ","Ꟗ":"ꟗ","Ꟙ":"ꟙ","Ꟶ":"ꟶ","ꭰ":"Ꭰ","ꭱ":"Ꭱ","ꭲ":"Ꭲ","ꭳ":"Ꭳ","ꭴ":"Ꭴ","ꭵ":"Ꭵ","ꭶ":"Ꭶ","ꭷ":"Ꭷ","ꭸ":"Ꭸ","ꭹ":"Ꭹ","ꭺ":"Ꭺ","ꭻ":"Ꭻ","ꭼ":"Ꭼ","ꭽ":"Ꭽ","ꭾ":"Ꭾ","ꭿ":"Ꭿ","ꮀ":"Ꮀ","ꮁ":"Ꮁ","ꮂ":"Ꮂ","ꮃ":"Ꮃ","ꮄ":"Ꮄ","ꮅ":"Ꮅ","ꮆ":"Ꮆ","ꮇ":"Ꮇ","ꮈ":"Ꮈ","ꮉ":"Ꮉ","ꮊ":"Ꮊ","ꮋ":"Ꮋ","ꮌ":"Ꮌ","ꮍ":"Ꮍ","ꮎ":"Ꮎ","ꮏ":"Ꮏ","ꮐ":"Ꮐ","ꮑ":"Ꮑ","ꮒ":"Ꮒ","ꮓ":"Ꮓ","ꮔ":"Ꮔ","ꮕ":"Ꮕ","ꮖ":"Ꮖ","ꮗ":"Ꮗ","ꮘ":"Ꮘ","ꮙ":"Ꮙ","ꮚ":"Ꮚ","ꮛ":"Ꮛ","ꮜ":"Ꮜ","ꮝ":"Ꮝ","ꮞ":"Ꮞ","ꮟ":"Ꮟ","ꮠ":"Ꮠ","ꮡ":"Ꮡ","ꮢ":"Ꮢ","ꮣ":"Ꮣ","ꮤ":"Ꮤ","ꮥ":"Ꮥ","ꮦ":"Ꮦ","ꮧ":"Ꮧ","ꮨ":"Ꮨ","ꮩ":"Ꮩ","ꮪ":"Ꮪ","ꮫ":"Ꮫ","ꮬ":"Ꮬ","ꮭ":"Ꮭ","ꮮ":"Ꮮ","ꮯ":"Ꮯ","ꮰ":"Ꮰ","ꮱ":"Ꮱ","ꮲ":"Ꮲ","ꮳ":"Ꮳ","ꮴ":"Ꮴ","ꮵ":"Ꮵ","ꮶ":"Ꮶ","ꮷ":"Ꮷ","ꮸ":"Ꮸ","ꮹ":"Ꮹ","ꮺ":"Ꮺ","ꮻ":"Ꮻ","ꮼ":"Ꮼ","ꮽ":"Ꮽ","ꮾ":"Ꮾ","ꮿ":"Ꮿ","ﬀ":"ff","ﬁ":"fi","ﬂ":"fl","ﬃ":"ffi","ﬄ":"ffl","ﬅ":"st","ﬆ":"st","ﬓ":"մն","ﬔ":"մե","ﬕ":"մի","ﬖ":"վն","ﬗ":"մխ","Ａ":"ａ","Ｂ":"ｂ","Ｃ":"ｃ","Ｄ":"ｄ","Ｅ":"ｅ","Ｆ":"ｆ","Ｇ":"ｇ","Ｈ":"ｈ","Ｉ":"ｉ","Ｊ":"ｊ","Ｋ":"ｋ","Ｌ":"ｌ","Ｍ":"ｍ","Ｎ":"ｎ","Ｏ":"ｏ","Ｐ":"ｐ","Ｑ":"ｑ","Ｒ":"ｒ","Ｓ":"ｓ","Ｔ":"ｔ","Ｕ":"ｕ","Ｖ":"ｖ","Ｗ":"ｗ","Ｘ":"ｘ","Ｙ":"ｙ","Ｚ":"ｚ","𐐀":"𐐨","𐐁":"𐐩","𐐂":"𐐪","𐐃":"𐐫","𐐄":"𐐬","𐐅":"𐐭","𐐆":"𐐮","𐐇":"𐐯","𐐈":"𐐰","𐐉":"𐐱","𐐊":"𐐲","𐐋":"𐐳","𐐌":"𐐴","𐐍":"𐐵","𐐎":"𐐶","𐐏":"𐐷","𐐐":"𐐸","𐐑":"𐐹","𐐒":"𐐺","𐐓":"𐐻","𐐔":"𐐼","𐐕":"𐐽","𐐖":"𐐾","𐐗":"𐐿","𐐘":"𐑀","𐐙":"𐑁","𐐚":"𐑂","𐐛":"𐑃","𐐜":"𐑄","𐐝":"𐑅","𐐞":"𐑆","𐐟":"𐑇","𐐠":"𐑈","𐐡":"𐑉","𐐢":"𐑊","𐐣":"𐑋","𐐤":"𐑌","𐐥":"𐑍","𐐦":"𐑎","𐐧":"𐑏","𐒰":"𐓘","𐒱":"𐓙","𐒲":"𐓚","𐒳":"𐓛","𐒴":"𐓜","𐒵":"𐓝","𐒶":"𐓞","𐒷":"𐓟","𐒸":"𐓠","𐒹":"𐓡","𐒺":"𐓢","𐒻":"𐓣","𐒼":"𐓤","𐒽":"𐓥","𐒾":"𐓦","𐒿":"𐓧","𐓀":"𐓨","𐓁":"𐓩","𐓂":"𐓪","𐓃":"𐓫","𐓄":"𐓬","𐓅":"𐓭","𐓆":"𐓮","𐓇":"𐓯","𐓈":"𐓰","𐓉":"𐓱","𐓊":"𐓲","𐓋":"𐓳","𐓌":"𐓴","𐓍":"𐓵","𐓎":"𐓶","𐓏":"𐓷","𐓐":"𐓸","𐓑":"𐓹","𐓒":"𐓺","𐓓":"𐓻","𐕰":"𐖗","𐕱":"𐖘","𐕲":"𐖙","𐕳":"𐖚","𐕴":"𐖛","𐕵":"𐖜","𐕶":"𐖝","𐕷":"𐖞","𐕸":"𐖟","𐕹":"𐖠","𐕺":"𐖡","𐕼":"𐖣","𐕽":"𐖤","𐕾":"𐖥","𐕿":"𐖦","𐖀":"𐖧","𐖁":"𐖨","𐖂":"𐖩","𐖃":"𐖪","𐖄":"𐖫","𐖅":"𐖬","𐖆":"𐖭","𐖇":"𐖮","𐖈":"𐖯","𐖉":"𐖰","𐖊":"𐖱","𐖌":"𐖳","𐖍":"𐖴","𐖎":"𐖵","𐖏":"𐖶","𐖐":"𐖷","𐖑":"𐖸","𐖒":"𐖹","𐖔":"𐖻","𐖕":"𐖼","𐲀":"𐳀","𐲁":"𐳁","𐲂":"𐳂","𐲃":"𐳃","𐲄":"𐳄","𐲅":"𐳅","𐲆":"𐳆","𐲇":"𐳇","𐲈":"𐳈","𐲉":"𐳉","𐲊":"𐳊","𐲋":"𐳋","𐲌":"𐳌","𐲍":"𐳍","𐲎":"𐳎","𐲏":"𐳏","𐲐":"𐳐","𐲑":"𐳑","𐲒":"𐳒","𐲓":"𐳓","𐲔":"𐳔","𐲕":"𐳕","𐲖":"𐳖","𐲗":"𐳗","𐲘":"𐳘","𐲙":"𐳙","𐲚":"𐳚","𐲛":"𐳛","𐲜":"𐳜","𐲝":"𐳝","𐲞":"𐳞","𐲟":"𐳟","𐲠":"𐳠","𐲡":"𐳡","𐲢":"𐳢","𐲣":"𐳣","𐲤":"𐳤","𐲥":"𐳥","𐲦":"𐳦","𐲧":"𐳧","𐲨":"𐳨","𐲩":"𐳩","𐲪":"𐳪","𐲫":"𐳫","𐲬":"𐳬","𐲭":"𐳭","𐲮":"𐳮","𐲯":"𐳯","𐲰":"𐳰","𐲱":"𐳱","𐲲":"𐳲","𑢠":"𑣀","𑢡":"𑣁","𑢢":"𑣂","𑢣":"𑣃","𑢤":"𑣄","𑢥":"𑣅","𑢦":"𑣆","𑢧":"𑣇","𑢨":"𑣈","𑢩":"𑣉","𑢪":"𑣊","𑢫":"𑣋","𑢬":"𑣌","𑢭":"𑣍","𑢮":"𑣎","𑢯":"𑣏","𑢰":"𑣐","𑢱":"𑣑","𑢲":"𑣒","𑢳":"𑣓","𑢴":"𑣔","𑢵":"𑣕","𑢶":"𑣖","𑢷":"𑣗","𑢸":"𑣘","𑢹":"𑣙","𑢺":"𑣚","𑢻":"𑣛","𑢼":"𑣜","𑢽":"𑣝","𑢾":"𑣞","𑢿":"𑣟","𖹀":"𖹠","𖹁":"𖹡","𖹂":"𖹢","𖹃":"𖹣","𖹄":"𖹤","𖹅":"𖹥","𖹆":"𖹦","𖹇":"𖹧","𖹈":"𖹨","𖹉":"𖹩","𖹊":"𖹪","𖹋":"𖹫","𖹌":"𖹬","𖹍":"𖹭","𖹎":"𖹮","𖹏":"𖹯","𖹐":"𖹰","𖹑":"𖹱","𖹒":"𖹲","𖹓":"𖹳","𖹔":"𖹴","𖹕":"𖹵","𖹖":"𖹶","𖹗":"𖹷","𖹘":"𖹸","𖹙":"𖹹","𖹚":"𖹺","𖹛":"𖹻","𖹜":"𖹼","𖹝":"𖹽","𖹞":"𖹾","𖹟":"𖹿","𞤀":"𞤢","𞤁":"𞤣","𞤂":"𞤤","𞤃":"𞤥","𞤄":"𞤦","𞤅":"𞤧","𞤆":"𞤨","𞤇":"𞤩","𞤈":"𞤪","𞤉":"𞤫","𞤊":"𞤬","𞤋":"𞤭","𞤌":"𞤮","𞤍":"𞤯","𞤎":"𞤰","𞤏":"𞤱","𞤐":"𞤲","𞤑":"𞤳","𞤒":"𞤴","𞤓":"𞤵","𞤔":"𞤶","𞤕":"𞤷","𞤖":"𞤸","𞤗":"𞤹","𞤘":"𞤺","𞤙":"𞤻","𞤚":"𞤼","𞤛":"𞤽","𞤜":"𞤾","𞤝":"𞤿","𞤞":"𞥀","𞤟":"𞥁","𞤠":"𞥂","𞤡":"𞥃"}$casefold$::jsonb AS datos),
 caracteres AS (
   SELECT caracter, posicion FROM regexp_split_to_table(normalize(p_texto,NFKC),'')
     WITH ORDINALITY AS c(caracter,posicion)
 )
 SELECT btrim(regexp_replace(coalesce(string_agg(coalesce(datos->>caracter,caracter),'' ORDER BY posicion),''),'[[:space:]]+',' ','g'))
 FROM caracteres CROSS JOIN mapa;
$_$;


--
-- Name: prioridad_estado_alerta(character varying); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.prioridad_estado_alerta(p_estado character varying) RETURNS integer
    LANGUAGE sql IMMUTABLE
    AS $$
 SELECT CASE p_estado WHEN 'PROGRAMADA' THEN 1 WHEN 'PROXIMA' THEN 2
   WHEN 'PENDIENTE' THEN 3 WHEN 'VENCIDA' THEN 4 ELSE 0 END;
$$;


--
-- Name: registrar_fallo_login(bigint); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.registrar_fallo_login(p_id_usuario bigint) RETURNS timestamp with time zone
    LANGUAGE plpgsql
    AS $$
DECLARE v_u RECORD; v_now TIMESTAMPTZ; v_count INTEGER;
BEGIN
 SELECT id_usuario,estado_cuenta,login_bloqueo_hasta_utc,login_fallos_desde_utc INTO v_u
   FROM mycar.usuario WHERE id_usuario=p_id_usuario FOR NO KEY UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'No existe usuario para registrar evento de login'; END IF;
 v_now:=clock_timestamp();
 IF v_u.estado_cuenta<>'ACTIVA' THEN RETURN v_u.login_bloqueo_hasta_utc; END IF;
 IF v_u.login_bloqueo_hasta_utc IS NOT NULL AND v_now<v_u.login_bloqueo_hasta_utc THEN
  -- Si está restringido, no verificar passwords ni almacenar más intentos.
  RETURN v_u.login_bloqueo_hasta_utc;
 END IF;
 IF v_u.login_bloqueo_hasta_utc IS NOT NULL AND v_now>=v_u.login_bloqueo_hasta_utc THEN
  UPDATE mycar.usuario SET login_bloqueo_hasta_utc=NULL,login_fallos_desde_utc=v_now WHERE id_usuario=p_id_usuario;
  v_u.login_fallos_desde_utc:=v_now;
 END IF;
 INSERT INTO mycar.intento_login_fallido(id_usuario,ocurrido_utc) VALUES(p_id_usuario,v_now);
 SELECT count(*) INTO v_count FROM mycar.intento_login_fallido
  WHERE id_usuario=p_id_usuario AND ocurrido_utc>=v_now-INTERVAL '10 minutes' AND ocurrido_utc<=v_now
    AND (v_u.login_fallos_desde_utc IS NULL OR ocurrido_utc>=v_u.login_fallos_desde_utc);
 IF v_count>=3 THEN
   UPDATE mycar.usuario SET login_bloqueo_hasta_utc=v_now+INTERVAL '10 minutes' WHERE id_usuario=p_id_usuario;
   RETURN v_now+INTERVAL '10 minutes';
 END IF;
 RETURN NULL;
END $$;


--
-- Name: reiniciar_fallos_login(bigint); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.reiniciar_fallos_login(p_id_usuario bigint) RETURNS void
    LANGUAGE plpgsql
    AS $$
DECLARE v_u mycar.usuario%ROWTYPE; v_now TIMESTAMPTZ;
BEGIN
 SELECT * INTO v_u FROM mycar.usuario WHERE id_usuario=p_id_usuario FOR NO KEY UPDATE;
 IF NOT FOUND OR v_u.estado_cuenta<>'ACTIVA' THEN RAISE EXCEPTION 'Cuenta sin autorización'; END IF;
 v_now:=clock_timestamp();
 IF v_u.login_bloqueo_hasta_utc IS NOT NULL AND v_now<v_u.login_bloqueo_hasta_utc THEN
  RAISE EXCEPTION 'Cuenta temporalmente restringida'; END IF;
 UPDATE mycar.usuario SET login_bloqueo_hasta_utc=NULL,login_fallos_desde_utc=v_now WHERE id_usuario=p_id_usuario;
END $$;


--
-- Name: sincronizar_alertas_vehiculo(bigint, bigint); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.sincronizar_alertas_vehiculo(p_id_vehiculo bigint, p_id_usuario bigint) RETURNS integer
    LANGUAGE plpgsql
    AS $$
DECLARE
 v_v mycar.vehiculo%ROWTYPE; v_a mycar.alerta%ROWTYPE;
 v_hoy DATE; v_km INTEGER; v_fecha_tiempo DATE; v_fecha_km DATE;
 v_id_lectura_km BIGINT; v_fecha_evidencia DATE; v_id_evidencia BIGINT;
 v_nuevo VARCHAR; v_anterior VARCHAR; v_cambios INTEGER:=0; v_now TIMESTAMPTZ;
BEGIN
 SELECT * INTO v_v FROM mycar.vehiculo
  WHERE id_vehiculo=p_id_vehiculo AND id_usuario=p_id_usuario AND estado_vehiculo='ACTIVO'
  FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Vehículo activo no autorizado para sincronización'; END IF;
 IF NOT EXISTS(SELECT 1 FROM mycar.usuario WHERE id_usuario=p_id_usuario AND estado_cuenta='ACTIVA') THEN
  RAISE EXCEPTION 'Cuenta sin autorización'; END IF;
 v_now:=clock_timestamp();
 v_hoy:=(v_now AT TIME ZONE 'America/Lima')::DATE;
 SELECT valor_km INTO v_km FROM mycar.lectura_kilometraje
   WHERE id_vehiculo=p_id_vehiculo ORDER BY fecha_lectura_utc DESC,id_lectura_km DESC LIMIT 1;
 -- I24: solo exigir lectura si hay alertas KM/AMBOS evaluables.
 IF v_km IS NULL AND EXISTS (
      SELECT 1 FROM mycar.alerta
       WHERE id_vehiculo=p_id_vehiculo
         AND estado IN ('PROGRAMADA','PROXIMA','PENDIENTE','VENCIDA')
         AND criterio IN ('POR_KILOMETRAJE','AMBOS')
    ) THEN
   RAISE EXCEPTION 'No hay lectura efectiva para el vehículo';
 END IF;

 FOR v_a IN SELECT * FROM mycar.alerta
   WHERE id_vehiculo=p_id_vehiculo AND estado IN ('PROGRAMADA','PROXIMA','PENDIENTE','VENCIDA')
   ORDER BY id_alerta FOR UPDATE
 LOOP
   v_fecha_tiempo:=NULL; v_fecha_km:=NULL; v_id_lectura_km:=NULL;
   IF v_a.criterio IN ('POR_TIEMPO','AMBOS') AND v_hoy>=v_a.fecha_objetivo+15 THEN
      v_fecha_tiempo:=v_a.fecha_objetivo+15;
   END IF;
   IF v_a.criterio IN ('POR_KILOMETRAJE','AMBOS') THEN
     SELECT l.id_lectura_km,(l.fecha_lectura_utc AT TIME ZONE 'America/Lima')::DATE
      INTO v_id_lectura_km,v_fecha_km
      FROM mycar.lectura_kilometraje l
      WHERE l.id_vehiculo=p_id_vehiculo AND l.fecha_lectura_utc>v_a.creada_utc
       AND 10::BIGINT*(l.valor_km::BIGINT-v_a.km_objetivo::BIGINT)>=v_a.intervalo_km::BIGINT
      ORDER BY l.fecha_lectura_utc ASC,l.id_lectura_km ASC LIMIT 1;
   END IF;
   v_fecha_evidencia:=NULL;v_id_evidencia:=NULL;
   IF v_fecha_tiempo IS NOT NULL AND (v_fecha_km IS NULL OR v_fecha_tiempo<=v_fecha_km) THEN
      v_fecha_evidencia:=v_fecha_tiempo;
   ELSIF v_fecha_km IS NOT NULL THEN
      v_fecha_evidencia:=v_fecha_km;v_id_evidencia:=v_id_lectura_km;
   END IF;
   IF v_a.fecha_vencida_verificable IS NOT NULL THEN
      v_fecha_evidencia:=v_a.fecha_vencida_verificable;
      v_id_evidencia:=v_a.id_lectura_vencida_evidencia;
   END IF;
   v_nuevo:=mycar.calcular_estado_alerta(v_a.criterio,v_a.fecha_objetivo,v_hoy,
                        v_a.km_objetivo,v_a.intervalo_km,coalesce(v_km,0));
   IF v_fecha_evidencia IS NOT NULL AND mycar.prioridad_estado_alerta(v_nuevo)<4 THEN
      v_nuevo:='VENCIDA';
   END IF;
   -- VENCIDA ya no pasa a ANULADA por +30 días (atención RF24 o anulación explícita EA08).
   IF v_nuevo IS DISTINCT FROM v_a.estado THEN
      v_anterior:=v_a.estado;
      UPDATE mycar.alerta SET estado=v_nuevo,version_fila=v_a.version_fila+1,
        fecha_estado_utc=v_now,
        fecha_vencida_verificable=coalesce(v_a.fecha_vencida_verificable,v_fecha_evidencia),
        id_lectura_vencida_evidencia=coalesce(v_a.id_lectura_vencida_evidencia,v_id_evidencia)
      WHERE id_alerta=v_a.id_alerta;
      INSERT INTO mycar.historial_alerta
       (id_alerta,estado_anterior,estado_nuevo,motivo,fecha_cambio_utc,id_lectura_evidencia,version_destino)
      VALUES(v_a.id_alerta,v_anterior,v_nuevo,'SINCRONIZACION_RF23',
        v_now,v_id_evidencia,v_a.version_fila+1);
      v_cambios:=v_cambios+1;
   END IF;
 END LOOP;
 RETURN v_cambios;
END $$;


--
-- Name: tr_historial_evidencia_vehiculo(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_historial_evidencia_vehiculo() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE v_alerta BIGINT; v_lectura BIGINT;
BEGIN
 IF NEW.id_lectura_evidencia IS NOT NULL THEN
  SELECT id_vehiculo INTO v_alerta FROM mycar.alerta WHERE id_alerta=NEW.id_alerta;
  SELECT id_vehiculo INTO v_lectura FROM mycar.lectura_kilometraje WHERE id_lectura_km=NEW.id_lectura_evidencia;
  IF v_alerta IS DISTINCT FROM v_lectura THEN RAISE EXCEPTION 'Historial cita lectura de otro vehículo'; END IF;
 END IF;
 RETURN NEW;
END $$;


--
-- Name: tr_historial_inmutable(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_historial_inmutable() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN RAISE EXCEPTION 'Historial de alertas append-only'; END $$;


--
-- Name: tr_lectura_inmutable(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_lectura_inmutable() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Lecturas KM de RF08/RF14 son inmutables; no DELETE';
    END IF;
    IF current_setting('mycar.rf16_permitir', true) IS DISTINCT FROM '1' THEN
        RAISE EXCEPTION 'Lecturas KM de RF08/RF14 son inmutables; no UPDATE/DELETE';
    END IF;
    IF NEW.id_lectura_km IS DISTINCT FROM OLD.id_lectura_km
        OR NEW.id_vehiculo IS DISTINCT FROM OLD.id_vehiculo
        OR NEW.origen IS DISTINCT FROM OLD.origen
        OR NEW.fecha_lectura_utc IS DISTINCT FROM OLD.fecha_lectura_utc
        OR NEW.id_operacion IS DISTINCT FROM OLD.id_operacion THEN
        RAISE EXCEPTION 'RF16 solo puede modificar valor_km de la lectura';
    END IF;
    IF NEW.valor_km IS NULL OR NEW.valor_km >= OLD.valor_km THEN
        RAISE EXCEPTION 'RF16 exige valor_km estrictamente menor al vigente';
    END IF;
    RETURN NEW;
END
$$;


--
-- Name: tr_repuesto_propietario(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_repuesto_propietario() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE v_prop_m BIGINT;v_prop_r BIGINT;
BEGIN
 SELECT v.id_usuario INTO v_prop_m FROM mycar.mantenimiento m
  JOIN mycar.vehiculo v ON v.id_vehiculo=m.id_vehiculo
  WHERE m.id_mantenimiento=NEW.id_mantenimiento;
 SELECT id_usuario INTO v_prop_r FROM mycar.repuesto WHERE id_repuesto=NEW.id_repuesto;
 IF v_prop_m IS NULL OR v_prop_r IS NULL OR v_prop_m<>v_prop_r THEN
  RAISE EXCEPTION 'Repuesto no pertenece al dueño del mantenimiento'; END IF;
 RETURN NEW;
END $$;


--
-- Name: tr_repuesto_propietario_inmutable(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_repuesto_propietario_inmutable() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
 IF NEW.id_usuario<>OLD.id_usuario THEN RAISE EXCEPTION 'No reasignar propietario de repuesto'; END IF;
 RETURN NEW;
END $$;


--
-- Name: tr_rf21_bloquear_anular_con_alerta_activa(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_rf21_bloquear_anular_con_alerta_activa() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
  v_id_alerta BIGINT;
BEGIN
  IF NEW.estado = 'ANULADO' AND OLD.estado IS DISTINCT FROM 'ANULADO' THEN
    SELECT a.id_alerta INTO v_id_alerta
      FROM mycar.alerta a
     WHERE a.id_mantenimiento_referencia = NEW.id_mantenimiento
       AND a.estado IN ('PROGRAMADA', 'PROXIMA', 'PENDIENTE', 'VENCIDA')
     ORDER BY a.id_alerta
     LIMIT 1;
    IF v_id_alerta IS NOT NULL THEN
      RAISE EXCEPTION 'RF21: anulación bloqueada por alerta activa %', v_id_alerta
        USING ERRCODE = 'check_violation';
    END IF;
    IF NEW.anulado_utc IS NULL THEN
      NEW.anulado_utc := clock_timestamp();
    END IF;
  END IF;
  RETURN NEW;
END;
$$;


--
-- Name: tr_usuario_edad(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_usuario_edad() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE v_hoy DATE := (clock_timestamp() AT TIME ZONE 'America/Lima')::DATE;
BEGIN
 IF NEW.fecha_nacimiento IS NULL OR
    extract(year FROM age(v_hoy,NEW.fecha_nacimiento)) NOT BETWEEN 18 AND 85 THEN
   RAISE EXCEPTION 'RF01: edad requerida entre 18 y 85 años';
 END IF;
 RETURN NEW;
END $$;


--
-- Name: tr_validar_alerta(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_validar_alerta() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
  v_tipo VARCHAR;
  v_ref RECORD;
  v_obj DATE;
  v_km_actual INTEGER;
  v_estado_inicial VARCHAR;
  v_hoy DATE;
BEGIN
  PERFORM 1 FROM mycar.vehiculo WHERE id_vehiculo = NEW.id_vehiculo FOR UPDATE;
  v_hoy := (clock_timestamp() AT TIME ZONE 'America/Lima')::DATE;

  IF TG_OP = 'INSERT' AND NOT EXISTS (
      SELECT 1 FROM mycar.vehiculo WHERE id_vehiculo = NEW.id_vehiculo AND estado_vehiculo = 'ACTIVO'
  ) THEN
    RAISE EXCEPTION 'RF22 solo programa sobre vehículo activo';
  END IF;

  SELECT codigo INTO v_tipo FROM mycar.tipo_mantenimiento WHERE id_tipo_mantenimiento = NEW.id_tipo_mantenimiento;
  IF TG_OP = 'INSERT' AND NOT EXISTS (
      SELECT 1 FROM mycar.tipo_mantenimiento WHERE id_tipo_mantenimiento = NEW.id_tipo_mantenimiento AND activo
  ) THEN
    RAISE EXCEPTION 'Tipo de mantenimiento no activo';
  END IF;
  IF v_tipo = 'OTRO' AND nullif(btrim(coalesce(NEW.servicio_otro, '')), '') IS NULL THEN
    RAISE EXCEPTION 'Alerta OTRO requiere servicio específico';
  END IF;
  IF v_tipo <> 'OTRO' AND NEW.servicio_otro IS NOT NULL THEN
    RAISE EXCEPTION 'Servicio específico solo para OTRO';
  END IF;

  IF TG_OP = 'INSERT' THEN
    IF NEW.origen_calculo = 'DESDE_HOY' AND NEW.id_mantenimiento_referencia IS NOT NULL THEN
      RAISE EXCEPTION 'DESDE_HOY no admite mantenimiento de referencia';
    END IF;
    IF NEW.origen_calculo = 'DESDE_MANTENIMIENTO' AND NEW.id_mantenimiento_referencia IS NULL THEN
      RAISE EXCEPTION 'DESDE_MANTENIMIENTO exige mantenimiento de referencia';
    END IF;
  END IF;

  IF NEW.criterio IN ('POR_TIEMPO', 'AMBOS') THEN
    IF NEW.unidad_tiempo = 'SEMANAS' THEN
      v_obj := NEW.fecha_base + NEW.cantidad_tiempo * 7;
    ELSE
      v_obj := (NEW.fecha_base + make_interval(months => NEW.cantidad_tiempo))::DATE;
    END IF;
    IF NEW.fecha_objetivo <> v_obj THEN
      RAISE EXCEPTION 'Fecha objetivo no coincide con base/intervalo';
    END IF;
    IF TG_OP = 'INSERT' AND NEW.fecha_objetivo <= v_hoy THEN
      RAISE EXCEPTION 'Fecha objetivo debe ser futura al crear alerta';
    END IF;
  END IF;

  IF TG_OP = 'INSERT' AND NEW.origen_calculo = 'DESDE_HOY'
     AND NEW.criterio IN ('POR_TIEMPO', 'AMBOS')
     AND NEW.fecha_base IS DISTINCT FROM v_hoy THEN
    RAISE EXCEPTION 'La fecha base cambió: revisar y confirmar de nuevo';
  END IF;

  IF TG_OP = 'INSERT' AND NEW.id_mantenimiento_referencia IS NOT NULL THEN
    SELECT m.id_mantenimiento, m.estado, m.id_tipo_mantenimiento, m.servicio_otro,
           m.fecha_servicio, m.km_servicio
      INTO v_ref
      FROM mycar.mantenimiento m
     WHERE m.id_mantenimiento = NEW.id_mantenimiento_referencia
       AND m.id_vehiculo = NEW.id_vehiculo;
    IF NOT FOUND THEN
      RAISE EXCEPTION 'Referencia mantenimiento no existe en este vehículo';
    END IF;
    IF v_ref.estado <> 'REALIZADO' OR v_ref.id_tipo_mantenimiento <> NEW.id_tipo_mantenimiento THEN
      RAISE EXCEPTION 'Mantenimiento de referencia no coincide/ no está REALIZADO';
    END IF;
    IF v_tipo = 'OTRO'
       AND mycar.normalizar_servicio_otro(coalesce(v_ref.servicio_otro, ''))
         <> mycar.normalizar_servicio_otro(coalesce(NEW.servicio_otro, '')) THEN
      RAISE EXCEPTION 'OTRO no coincide con mantenimiento de referencia';
    END IF;
    IF NEW.origen_calculo = 'DESDE_MANTENIMIENTO' THEN
      IF NEW.criterio IN ('POR_TIEMPO', 'AMBOS')
         AND NEW.fecha_base IS DISTINCT FROM v_ref.fecha_servicio THEN
        RAISE EXCEPTION 'fecha_base debe coincidir con fecha_servicio del mantenimiento';
      END IF;
      IF NEW.criterio IN ('POR_KILOMETRAJE', 'AMBOS')
         AND NEW.km_base IS DISTINCT FROM v_ref.km_servicio THEN
        RAISE EXCEPTION 'km_base debe coincidir con km_servicio del mantenimiento';
      END IF;
    END IF;
  END IF;

  IF TG_OP = 'INSERT' THEN
    SELECT valor_km INTO v_km_actual
      FROM mycar.lectura_kilometraje
     WHERE id_vehiculo = NEW.id_vehiculo
     ORDER BY fecha_lectura_utc DESC, id_lectura_km DESC
     LIMIT 1;

    IF NEW.criterio IN ('POR_KILOMETRAJE', 'AMBOS') THEN
      IF v_km_actual IS NULL THEN
        RAISE EXCEPTION 'No hay lectura base del vehículo';
      END IF;
      IF NEW.origen_calculo = 'DESDE_HOY' AND v_km_actual IS DISTINCT FROM NEW.km_base THEN
        RAISE EXCEPTION 'km_base debe coincidir con última lectura';
      END IF;
      IF NEW.km_objetivo IS NULL OR NEW.km_objetivo <= v_km_actual THEN
        RAISE EXCEPTION 'Kilometraje objetivo debe superar el vigente';
      END IF;
    END IF;

    v_estado_inicial := mycar.calcular_estado_alerta(
        NEW.criterio, NEW.fecha_objetivo, v_hoy, NEW.km_objetivo, NEW.intervalo_km,
        coalesce(v_km_actual, 0));
    IF NEW.estado IS DISTINCT FROM v_estado_inicial THEN
      RAISE EXCEPTION 'Estado inicial RF22 inválido: esperado %, recibido %',
          v_estado_inicial, NEW.estado;
    END IF;
    IF NEW.version_fila <> 0 THEN
      RAISE EXCEPTION 'Alerta inicia en version_fila=0';
    END IF;
  END IF;

  IF TG_OP = 'UPDATE' THEN
    IF ROW(NEW.id_vehiculo, NEW.id_tipo_mantenimiento, NEW.criterio, NEW.origen, NEW.categoria,
           NEW.origen_calculo, NEW.servicio_otro, NEW.unidad_tiempo, NEW.cantidad_tiempo, NEW.fecha_base,
           NEW.fecha_objetivo, NEW.km_objetivo, NEW.km_base, NEW.intervalo_km,
           NEW.id_mantenimiento_referencia, NEW.firma_equivalencia, NEW.creada_utc)
       IS DISTINCT FROM
       ROW(OLD.id_vehiculo, OLD.id_tipo_mantenimiento, OLD.criterio, OLD.origen, OLD.categoria,
           OLD.origen_calculo, OLD.servicio_otro, OLD.unidad_tiempo, OLD.cantidad_tiempo, OLD.fecha_base,
           OLD.fecha_objetivo, OLD.km_objetivo, OLD.km_base, OLD.intervalo_km,
           OLD.id_mantenimiento_referencia, OLD.firma_equivalencia, OLD.creada_utc) THEN
      RAISE EXCEPTION 'Atributos de identidad/criterio de alerta no se modifican en RF23';
    END IF;
    IF OLD.fecha_vencida_verificable IS NOT NULL
       AND NEW.fecha_vencida_verificable IS DISTINCT FROM OLD.fecha_vencida_verificable THEN
      RAISE EXCEPTION 'Primera fecha VENCIDA es inmutable';
    END IF;
    IF NEW.estado <> OLD.estado AND NEW.version_fila <> OLD.version_fila + 1 THEN
      RAISE EXCEPTION 'Cada cambio real incrementa version_fila en uno';
    END IF;
    IF NEW.estado = OLD.estado AND NEW.version_fila <> OLD.version_fila THEN
      RAISE EXCEPTION 'Sin cambio no se incrementa version_fila';
    END IF;
  END IF;
  RETURN NEW;
END $$;


--
-- Name: tr_validar_evidencia_alerta(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_validar_evidencia_alerta() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE v_l RECORD;v_fecha DATE;v_primera BIGINT;
BEGIN
 IF NEW.id_lectura_vencida_evidencia IS NOT NULL THEN
  SELECT id_lectura_km,id_vehiculo,valor_km,fecha_lectura_utc INTO v_l
    FROM mycar.lectura_kilometraje WHERE id_lectura_km=NEW.id_lectura_vencida_evidencia;
  IF NOT FOUND THEN RAISE EXCEPTION 'Lectura evidencia no existe'; END IF;
  IF v_l.id_vehiculo<>NEW.id_vehiculo OR NEW.km_objetivo IS NULL OR
   v_l.fecha_lectura_utc<=NEW.creada_utc OR
   10::BIGINT*(v_l.valor_km::BIGINT-NEW.km_objetivo::BIGINT)<NEW.intervalo_km::BIGINT THEN
    RAISE EXCEPTION 'Lectura no demuestra la VENCIDA de esta alerta'; END IF;
  SELECT l.id_lectura_km INTO v_primera FROM mycar.lectura_kilometraje l
   WHERE l.id_vehiculo=NEW.id_vehiculo AND l.fecha_lectura_utc>NEW.creada_utc
    AND 10::BIGINT*(l.valor_km::BIGINT-NEW.km_objetivo::BIGINT)>=NEW.intervalo_km::BIGINT
   ORDER BY l.fecha_lectura_utc,l.id_lectura_km LIMIT 1;
  IF v_primera IS DISTINCT FROM NEW.id_lectura_vencida_evidencia THEN
    RAISE EXCEPTION 'Debe referenciar primera lectura VENCIDA verificable'; END IF;
  v_fecha:=(v_l.fecha_lectura_utc AT TIME ZONE 'America/Lima')::DATE;
  IF NEW.fecha_vencida_verificable IS DISTINCT FROM v_fecha THEN
    RAISE EXCEPTION 'Fecha VENCIDA KM debe ser fecha local de lectura'; END IF;
 END IF;
 RETURN NEW;
END $$;


--
-- Name: tr_validar_lectura(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_validar_lectura() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE v_estado VARCHAR;v_ultima INTEGER;v_prop BIGINT;v_op RECORD;
BEGIN
 SELECT estado_vehiculo,id_usuario INTO v_estado,v_prop FROM mycar.vehiculo
  WHERE id_vehiculo=NEW.id_vehiculo FOR UPDATE;
 IF NOT FOUND OR v_estado<>'ACTIVO' THEN RAISE EXCEPTION 'Lectura solo para vehículo activo'; END IF;
 SELECT id_usuario,tipo_operacion INTO v_op FROM mycar.operacion_idempotente WHERE id_operacion=NEW.id_operacion;
 IF NOT FOUND THEN RAISE EXCEPTION 'No hay operación idempotente para la lectura'; END IF;
 IF v_op.id_usuario<>v_prop OR
   (NEW.origen='INICIAL' AND v_op.tipo_operacion<>'REGISTRAR_VEHICULO') OR
   (NEW.origen='ACTUALIZACION' AND v_op.tipo_operacion<>'ACTUALIZAR_KM') THEN
   RAISE EXCEPTION 'Operación idempotente no pertenece a lectura/usuario'; END IF;
 SELECT valor_km INTO v_ultima FROM mycar.lectura_kilometraje WHERE id_vehiculo=NEW.id_vehiculo
   ORDER BY fecha_lectura_utc DESC,id_lectura_km DESC LIMIT 1;
 IF NEW.origen='INICIAL' AND v_ultima IS NOT NULL THEN RAISE EXCEPTION 'La lectura inicial ya existe'; END IF;
 IF NEW.origen='ACTUALIZACION' AND (v_ultima IS NULL OR NEW.valor_km<=v_ultima) THEN
   RAISE EXCEPTION 'RF14 requiere kilometraje estrictamente mayor al vigente'; END IF;
 RETURN NEW;
END $$;


--
-- Name: tr_validar_mantenimiento(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_validar_mantenimiento() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE v_lectura RECORD; v_tipo VARCHAR;
BEGIN
 -- Serializa altas RF17 y altas RF22 sobre el mismo vehículo; service debe respetar mismo orden.
 PERFORM 1 FROM mycar.vehiculo WHERE id_vehiculo=NEW.id_vehiculo FOR UPDATE;
 IF TG_OP='UPDATE' THEN
  IF NEW.id_vehiculo<>OLD.id_vehiculo THEN RAISE EXCEPTION 'No cambiar vehículo del mantenimiento'; END IF;
 END IF;
 IF TG_OP='INSERT' AND NOT EXISTS (SELECT 1 FROM mycar.vehiculo WHERE id_vehiculo=NEW.id_vehiculo AND estado_vehiculo='ACTIVO') THEN
  RAISE EXCEPTION 'RF17 registra solo sobre vehículo activo'; END IF;
 IF NEW.fecha_servicio>(clock_timestamp() AT TIME ZONE 'America/Lima')::DATE THEN
  RAISE EXCEPTION 'Fecha de mantenimiento no puede ser futura'; END IF;
 SELECT codigo INTO v_tipo FROM mycar.tipo_mantenimiento WHERE id_tipo_mantenimiento=NEW.id_tipo_mantenimiento;
 IF TG_OP='INSERT' AND NOT EXISTS (SELECT 1 FROM mycar.tipo_mantenimiento WHERE id_tipo_mantenimiento=NEW.id_tipo_mantenimiento AND activo) THEN
  RAISE EXCEPTION 'Tipo de mantenimiento no activo'; END IF;
 IF v_tipo='OTRO' AND nullif(btrim(coalesce(NEW.servicio_otro,'')),'') IS NULL THEN RAISE EXCEPTION 'Servicio OTRO requiere especificación'; END IF;
 IF v_tipo<>'OTRO' AND NEW.servicio_otro IS NOT NULL THEN RAISE EXCEPTION 'Servicio OTRO solo con tipo OTRO'; END IF;
 IF NEW.origen_km_servicio='LECTURA' THEN
  SELECT valor_km,fecha_lectura_utc INTO v_lectura FROM mycar.lectura_kilometraje
    WHERE id_lectura_km=NEW.id_lectura_km_referencia AND id_vehiculo=NEW.id_vehiculo;
  IF NOT FOUND THEN RAISE EXCEPTION 'Lectura de mantenimiento no existe en este vehículo'; END IF;
  IF v_lectura.valor_km<>NEW.km_servicio THEN
    RAISE EXCEPTION 'KM servicio debe coincidir con lectura del mismo vehículo'; END IF;
  IF NEW.fecha_servicio < (v_lectura.fecha_lectura_utc AT TIME ZONE 'America/Lima')::DATE THEN
    RAISE EXCEPTION 'Fecha de servicio no compatible con lectura seleccionada'; END IF;
 END IF;
 RETURN NEW;
END $$;


--
-- Name: tr_validar_vehiculo(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_validar_vehiculo() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE v_motor RECORD; v_comb VARCHAR; v_aceite VARCHAR; v_hoy INTEGER;
BEGIN
 SELECT codigo,es_electrico INTO v_motor FROM mycar.tipo_motor WHERE id_tipo_motor=NEW.id_tipo_motor;
 IF NOT FOUND THEN RAISE EXCEPTION 'Motor no existe'; END IF;
 v_hoy:=EXTRACT(YEAR FROM (clock_timestamp() AT TIME ZONE 'America/Lima'))::INTEGER;
 IF NEW.anio_fabricacion>v_hoy THEN RAISE EXCEPTION 'El año de fabricación no puede ser futuro'; END IF;
 IF v_motor.codigo='OTRO' AND nullif(btrim(coalesce(NEW.tipo_motor_otro,'')),'') IS NULL THEN
  RAISE EXCEPTION 'Motor OTRO requiere detalle'; END IF;
 IF v_motor.codigo<>'OTRO' AND NEW.tipo_motor_otro IS NOT NULL THEN RAISE EXCEPTION 'Detalle de motor solo aplica a OTRO'; END IF;
 IF v_motor.es_electrico THEN
  IF NEW.id_combustible IS NOT NULL OR NEW.combustible_otro IS NOT NULL OR
     NEW.id_tipo_aceite IS NOT NULL OR NEW.tipo_aceite_otro IS NOT NULL OR NEW.numero_motor IS NOT NULL THEN
    RAISE EXCEPTION 'Motor eléctrico: combustible/aceite/número motor no aplican'; END IF;
 ELSE
  IF NEW.id_combustible IS NULL THEN RAISE EXCEPTION 'Combustible obligatorio salvo motor eléctrico'; END IF;
  SELECT codigo INTO v_comb FROM mycar.combustible WHERE id_combustible=NEW.id_combustible;
  IF v_comb='OTRO' AND nullif(btrim(coalesce(NEW.combustible_otro,'')),'') IS NULL THEN
    RAISE EXCEPTION 'Combustible OTRO requiere detalle'; END IF;
  IF v_comb<>'OTRO' AND NEW.combustible_otro IS NOT NULL THEN RAISE EXCEPTION 'Detalle combustible solo para OTRO'; END IF;
  IF NEW.id_tipo_aceite IS NOT NULL THEN
   SELECT codigo INTO v_aceite FROM mycar.tipo_aceite WHERE id_tipo_aceite=NEW.id_tipo_aceite;
   IF v_aceite='OTRO' AND nullif(btrim(coalesce(NEW.tipo_aceite_otro,'')),'') IS NULL THEN
     RAISE EXCEPTION 'Aceite OTRO requiere detalle'; END IF;
   IF v_aceite<>'OTRO' AND NEW.tipo_aceite_otro IS NOT NULL THEN RAISE EXCEPTION 'Detalle aceite solo para OTRO'; END IF;
  ELSIF NEW.tipo_aceite_otro IS NOT NULL THEN RAISE EXCEPTION 'No hay aceite OTRO seleccionado'; END IF;
 END IF;
 IF TG_OP='UPDATE' THEN
  IF NEW.id_usuario<>OLD.id_usuario THEN RAISE EXCEPTION 'Propietario de vehículo es inmutable'; END IF;
 END IF;
 RETURN NEW;
END $$;


--
-- Name: tr_validar_version_historial(); Type: FUNCTION; Schema: mycar; Owner: -
--

CREATE FUNCTION mycar.tr_validar_version_historial() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE v_a RECORD;
BEGIN
 SELECT estado,version_fila INTO v_a FROM mycar.alerta WHERE id_alerta=NEW.id_alerta FOR UPDATE;
 IF NOT FOUND OR v_a.estado IS DISTINCT FROM NEW.estado_nuevo OR
    v_a.version_fila IS DISTINCT FROM NEW.version_destino THEN
    RAISE EXCEPTION 'Historial y estado/version de alerta deben coincidir en la misma transacción';
 END IF;
 RETURN NEW;
END $$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alerta; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.alerta (
    id_alerta bigint NOT NULL,
    id_vehiculo bigint NOT NULL,
    id_tipo_mantenimiento bigint NOT NULL,
    criterio character varying(24) NOT NULL,
    origen character varying(24) DEFAULT 'MANUAL'::character varying NOT NULL,
    categoria character varying(32) DEFAULT 'MANTENIMIENTO'::character varying NOT NULL,
    servicio_otro character varying(160),
    unidad_tiempo character varying(24),
    cantidad_tiempo integer,
    fecha_base date,
    id_mantenimiento_referencia bigint,
    creada_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    fecha_objetivo date,
    km_objetivo integer,
    km_base integer,
    intervalo_km integer,
    estado character varying(16) NOT NULL,
    fecha_vencida_verificable date,
    fecha_estado_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    version_fila integer DEFAULT 0 NOT NULL,
    id_lectura_vencida_evidencia bigint,
    firma_equivalencia character(64) NOT NULL,
    origen_calculo character varying(24) DEFAULT 'DESDE_HOY'::character varying NOT NULL,
    id_mantenimiento_atencion bigint,
    CONSTRAINT alerta_categoria_check CHECK (((categoria)::text = 'MANTENIMIENTO'::text)),
    CONSTRAINT alerta_criterio_check CHECK (((criterio)::text = ANY (ARRAY[('POR_TIEMPO'::character varying)::text, ('POR_KILOMETRAJE'::character varying)::text, ('AMBOS'::character varying)::text]))),
    CONSTRAINT alerta_estado_check CHECK (((estado)::text = ANY (ARRAY[('PROGRAMADA'::character varying)::text, ('PROXIMA'::character varying)::text, ('PENDIENTE'::character varying)::text, ('VENCIDA'::character varying)::text, ('ANULADA'::character varying)::text, ('REALIZADA'::character varying)::text]))),
    CONSTRAINT alerta_firma_equivalencia_check CHECK ((firma_equivalencia ~ '^[a-f0-9]{64}$'::text)),
    CONSTRAINT alerta_origen_check CHECK (((origen)::text = 'MANUAL'::text)),
    CONSTRAINT alerta_version_fila_check CHECK ((version_fila >= 0)),
    CONSTRAINT ck_alerta_km CHECK (((((criterio)::text = 'POR_TIEMPO'::text) AND (km_base IS NULL) AND (intervalo_km IS NULL) AND (km_objetivo IS NULL)) OR (((criterio)::text = ANY (ARRAY[('POR_KILOMETRAJE'::character varying)::text, ('AMBOS'::character varying)::text])) AND (km_base IS NOT NULL) AND (intervalo_km IS NOT NULL) AND (km_objetivo IS NOT NULL) AND (km_base > 0) AND (intervalo_km > 0) AND (km_objetivo = (km_base + intervalo_km)) AND (km_objetivo > km_base)))),
    CONSTRAINT ck_alerta_origen_calculo CHECK (((origen_calculo)::text = ANY (ARRAY[('DESDE_HOY'::character varying)::text, ('DESDE_MANTENIMIENTO'::character varying)::text]))),
    CONSTRAINT ck_alerta_tiempo CHECK (((((criterio)::text = 'POR_KILOMETRAJE'::text) AND (unidad_tiempo IS NULL) AND (cantidad_tiempo IS NULL) AND (fecha_base IS NULL) AND (fecha_objetivo IS NULL)) OR (((criterio)::text = ANY (ARRAY[('POR_TIEMPO'::character varying)::text, ('AMBOS'::character varying)::text])) AND ((unidad_tiempo)::text = ANY (ARRAY[('SEMANAS'::character varying)::text, ('MESES'::character varying)::text])) AND (unidad_tiempo IS NOT NULL) AND (cantidad_tiempo IS NOT NULL) AND (cantidad_tiempo > 0) AND (fecha_base IS NOT NULL) AND (fecha_objetivo IS NOT NULL)))),
    CONSTRAINT ck_alerta_vencida_evidencia CHECK ((((id_lectura_vencida_evidencia IS NULL) OR (fecha_vencida_verificable IS NOT NULL)) AND (((estado)::text <> 'VENCIDA'::text) OR (fecha_vencida_verificable IS NOT NULL))))
);


--
-- Name: alerta_id_alerta_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.alerta ALTER COLUMN id_alerta ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.alerta_id_alerta_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: codigo_recuperacion; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.codigo_recuperacion (
    id_codigo bigint NOT NULL,
    id_usuario bigint NOT NULL,
    codigo_hash character(64) NOT NULL,
    estado character varying(16) NOT NULL,
    expira_utc timestamp with time zone NOT NULL,
    creado_utc timestamp with time zone NOT NULL,
    consumido_utc timestamp with time zone,
    intentos_fallidos integer DEFAULT 0 NOT NULL,
    CONSTRAINT codigo_recuperacion_estado_check CHECK (((estado)::text = ANY (ARRAY[('ACTIVO'::character varying)::text, ('CONSUMIDO'::character varying)::text, ('INVALIDADO'::character varying)::text]))),
    CONSTRAINT codigo_recuperacion_intentos_fallidos_check CHECK ((intentos_fallidos >= 0))
);


--
-- Name: codigo_recuperacion_id_codigo_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

CREATE SEQUENCE mycar.codigo_recuperacion_id_codigo_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: codigo_recuperacion_id_codigo_seq; Type: SEQUENCE OWNED BY; Schema: mycar; Owner: -
--

ALTER SEQUENCE mycar.codigo_recuperacion_id_codigo_seq OWNED BY mycar.codigo_recuperacion.id_codigo;


--
-- Name: combustible; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.combustible (
    id_combustible bigint NOT NULL,
    codigo character varying(50) NOT NULL,
    nombre character varying(100) NOT NULL
);


--
-- Name: combustible_id_combustible_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.combustible ALTER COLUMN id_combustible ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.combustible_id_combustible_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: config_recordatorio_km; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.config_recordatorio_km (
    id_vehiculo bigint NOT NULL,
    frecuencia character varying(24) DEFAULT 'INTERDIARIO'::character varying NOT NULL,
    estado character varying(12) DEFAULT 'PAUSADO'::character varying NOT NULL,
    fecha_base_utc timestamp with time zone NOT NULL,
    proximo_envio_utc timestamp with time zone,
    ultimo_envio_utc timestamp with time zone,
    CONSTRAINT config_recordatorio_km_estado_check CHECK (((estado)::text = ANY (ARRAY[('PAUSADO'::character varying)::text, ('ACTIVO'::character varying)::text]))),
    CONSTRAINT config_recordatorio_km_frecuencia_check CHECK (((frecuencia)::text = 'INTERDIARIO'::text))
);


--
-- Name: config_recordatorio_km_usuario; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.config_recordatorio_km_usuario (
    id_usuario bigint NOT NULL,
    estado_recordatorios character varying(16) DEFAULT 'PAUSADO'::character varying NOT NULL,
    CONSTRAINT config_recordatorio_km_usuario_estado_recordatorios_check CHECK (((estado_recordatorios)::text = ANY (ARRAY[('PAUSADO'::character varying)::text, ('ACTIVO'::character varying)::text])))
);


--
-- Name: control_verificacion; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.control_verificacion (
    id_control uuid NOT NULL,
    finalidad character varying(16) NOT NULL,
    tipo character varying(8) NOT NULL,
    clave_sujeto bytea NOT NULL,
    correo_normalizado character varying(254),
    credencial_hash bytea,
    fallos_desde_utc timestamp with time zone,
    fallos smallint DEFAULT 0 NOT NULL,
    bloqueo_hasta_utc timestamp with time zone,
    solicitudes_desde_utc timestamp with time zone,
    solicitudes smallint DEFAULT 0 NOT NULL,
    despachos_desde_utc timestamp with time zone,
    despachos smallint DEFAULT 0 NOT NULL,
    backoff_hasta_utc timestamp with time zone,
    creado_utc timestamp with time zone NOT NULL,
    ultimo_uso_utc timestamp with time zone NOT NULL,
    CONSTRAINT control_verificacion_check CHECK (((fallos = 0) = (fallos_desde_utc IS NULL))),
    CONSTRAINT control_verificacion_check1 CHECK (((bloqueo_hasta_utc IS NULL) OR ((fallos = 3) AND (bloqueo_hasta_utc > fallos_desde_utc)))),
    CONSTRAINT control_verificacion_check2 CHECK (((solicitudes = 0) = (solicitudes_desde_utc IS NULL))),
    CONSTRAINT control_verificacion_check3 CHECK (((despachos = 0) = (despachos_desde_utc IS NULL))),
    CONSTRAINT control_verificacion_check4 CHECK (((((tipo)::text = 'CORREO'::text) AND (credencial_hash IS NULL) AND (correo_normalizado IS NOT NULL) AND ((correo_normalizado)::text = lower(btrim((correo_normalizado)::text))) AND ((length((correo_normalizado)::text) >= 5) AND (length((correo_normalizado)::text) <= 254)) AND (solicitudes = 0) AND (despachos = 0)) OR (((tipo)::text = 'ORIGEN'::text) AND (correo_normalizado IS NULL) AND (credencial_hash IS NOT NULL) AND (fallos = 0) AND (bloqueo_hasta_utc IS NULL)))),
    CONSTRAINT control_verificacion_clave_sujeto_check CHECK ((octet_length(clave_sujeto) = 32)),
    CONSTRAINT control_verificacion_credencial_hash_check CHECK ((octet_length(credencial_hash) = 32)),
    CONSTRAINT control_verificacion_despachos_check CHECK (((despachos >= 0) AND (despachos <= 12))),
    CONSTRAINT control_verificacion_fallos_check CHECK (((fallos >= 0) AND (fallos <= 3))),
    CONSTRAINT control_verificacion_finalidad_check CHECK (((finalidad)::text = 'REGISTRO'::text)),
    CONSTRAINT control_verificacion_solicitudes_check CHECK (((solicitudes >= 0) AND (solicitudes <= 60))),
    CONSTRAINT control_verificacion_tipo_check CHECK (((tipo)::text = ANY (ARRAY[('CORREO'::character varying)::text, ('ORIGEN'::character varying)::text])))
);


--
-- Name: correccion_lectura_kilometraje; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.correccion_lectura_kilometraje (
    id_correccion bigint NOT NULL,
    id_lectura_km bigint NOT NULL,
    id_vehiculo bigint NOT NULL,
    id_usuario bigint NOT NULL,
    km_anterior numeric(9,2) NOT NULL,
    km_nuevo numeric(9,2) NOT NULL,
    km_penultimo numeric(9,2) NOT NULL,
    motivo character varying(200) NOT NULL,
    id_operacion uuid NOT NULL,
    fecha_rectificacion_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    CONSTRAINT ck_correccion_intervalo_estricto CHECK (((km_penultimo < km_nuevo) AND (km_nuevo < km_anterior))),
    CONSTRAINT correccion_lectura_kilometraje_km_anterior_check CHECK ((km_anterior > (0)::numeric)),
    CONSTRAINT correccion_lectura_kilometraje_km_nuevo_check CHECK ((km_nuevo > (0)::numeric)),
    CONSTRAINT correccion_lectura_kilometraje_km_penultimo_check CHECK ((km_penultimo > (0)::numeric))
);


--
-- Name: correccion_lectura_kilometraje_id_correccion_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.correccion_lectura_kilometraje ALTER COLUMN id_correccion ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.correccion_lectura_kilometraje_id_correccion_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: dispositivo_push; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.dispositivo_push (
    id_dispositivo_push bigint NOT NULL,
    id_usuario bigint NOT NULL,
    id_instalacion uuid NOT NULL,
    proveedor character varying(16) DEFAULT 'FCM'::character varying NOT NULL,
    token text NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    creado_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    actualizado_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    CONSTRAINT dispositivo_push_proveedor_check CHECK (((proveedor)::text = 'FCM'::text))
);


--
-- Name: dispositivo_push_id_dispositivo_push_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.dispositivo_push ALTER COLUMN id_dispositivo_push ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.dispositivo_push_id_dispositivo_push_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: emision_codigo; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.emision_codigo (
    id_emision uuid NOT NULL,
    id_operacion uuid NOT NULL,
    finalidad character varying(16) NOT NULL,
    generacion bigint NOT NULL,
    id_control_correo uuid NOT NULL,
    tipo_correo character varying(8) DEFAULT 'CORREO'::character varying NOT NULL,
    estado_codigo character varying(12) NOT NULL,
    estado_envio character varying(12) NOT NULL,
    estado_cupo character varying(12) NOT NULL,
    estado_entrega character varying(12) DEFAULT 'DESCONOCIDA'::character varying NOT NULL,
    verificador bytea,
    clave_verificador_version smallint,
    payload_cifrado bytea,
    nonce bytea,
    clave_cifrado_id character varying(40),
    proveedor character varying(16) NOT NULL,
    clave_idempotencia_proveedor character varying(100) NOT NULL,
    id_proveedor character varying(128),
    error_categoria character varying(40),
    creada_utc timestamp with time zone NOT NULL,
    reserva_hasta_utc timestamp with time zone NOT NULL,
    primer_despacho_utc timestamp with time zone,
    vence_codigo_utc timestamp with time zone,
    aceptada_utc timestamp with time zone,
    cerrada_utc timestamp with time zone,
    intentos_despacho smallint DEFAULT 0 NOT NULL,
    proximo_intento_utc timestamp with time zone,
    lease_id uuid,
    lease_hasta_utc timestamp with time zone,
    CONSTRAINT emision_codigo_check CHECK ((reserva_hasta_utc = (creada_utc + '00:02:00'::interval))),
    CONSTRAINT emision_codigo_check1 CHECK ((((primer_despacho_utc IS NULL) AND (vence_codigo_utc IS NULL)) OR ((primer_despacho_utc IS NOT NULL) AND (vence_codigo_utc = (primer_despacho_utc + '00:10:00'::interval))))),
    CONSTRAINT emision_codigo_check2 CHECK ((((estado_envio)::text <> 'ACEPTADO'::text) OR ((aceptada_utc IS NOT NULL) AND (id_proveedor IS NOT NULL) AND ((estado_cupo)::text = 'CONFIRMADO'::text)))),
    CONSTRAINT emision_codigo_check3 CHECK ((((estado_cupo)::text <> 'CONFIRMADO'::text) OR (aceptada_utc IS NOT NULL))),
    CONSTRAINT emision_codigo_check4 CHECK ((((estado_cupo)::text <> 'INCIERTO'::text) OR (primer_despacho_utc IS NOT NULL))),
    CONSTRAINT emision_codigo_check5 CHECK ((((estado_codigo)::text = ANY (ARRAY[('CANCELADO'::character varying)::text, ('VENCIDO'::character varying)::text, ('CONSUMIDO'::character varying)::text])) = (cerrada_utc IS NOT NULL))),
    CONSTRAINT emision_codigo_check6 CHECK (((verificador IS NULL) = (clave_verificador_version IS NULL))),
    CONSTRAINT emision_codigo_check7 CHECK ((((payload_cifrado IS NULL) AND (nonce IS NULL) AND (clave_cifrado_id IS NULL)) OR ((payload_cifrado IS NOT NULL) AND (nonce IS NOT NULL) AND (clave_cifrado_id IS NOT NULL)))),
    CONSTRAINT emision_codigo_check8 CHECK (((lease_id IS NULL) = (lease_hasta_utc IS NULL))),
    CONSTRAINT emision_codigo_estado_codigo_check CHECK (((estado_codigo)::text = ANY (ARRAY[('RESERVADO'::character varying)::text, ('ACTIVO'::character varying)::text, ('CANCELADO'::character varying)::text, ('VENCIDO'::character varying)::text, ('CONSUMIDO'::character varying)::text]))),
    CONSTRAINT emision_codigo_estado_cupo_check CHECK (((estado_cupo)::text = ANY (ARRAY[('RESERVADO'::character varying)::text, ('CONFIRMADO'::character varying)::text, ('LIBERADO'::character varying)::text, ('INCIERTO'::character varying)::text]))),
    CONSTRAINT emision_codigo_estado_entrega_check CHECK (((estado_entrega)::text = ANY (ARRAY[('DESCONOCIDA'::character varying)::text, ('ENTREGADO'::character varying)::text, ('REBOTADO'::character varying)::text, ('FALLIDO'::character varying)::text]))),
    CONSTRAINT emision_codigo_estado_envio_check CHECK (((estado_envio)::text = ANY (ARRAY[('PENDIENTE'::character varying)::text, ('EN_CURSO'::character varying)::text, ('ACEPTADO'::character varying)::text, ('RECHAZADO'::character varying)::text, ('INCIERTO'::character varying)::text]))),
    CONSTRAINT emision_codigo_finalidad_check CHECK (((finalidad)::text = 'REGISTRO'::text)),
    CONSTRAINT emision_codigo_generacion_check CHECK ((generacion > 0)),
    CONSTRAINT emision_codigo_intentos_despacho_check CHECK (((intentos_despacho >= 0) AND (intentos_despacho <= 4))),
    CONSTRAINT emision_codigo_nonce_check CHECK ((octet_length(nonce) = 12)),
    CONSTRAINT emision_codigo_payload_cifrado_check CHECK ((octet_length(payload_cifrado) <= 8192)),
    CONSTRAINT emision_codigo_tipo_correo_check CHECK (((tipo_correo)::text = 'CORREO'::text)),
    CONSTRAINT emision_codigo_verificador_check CHECK ((octet_length(verificador) = 32))
);


--
-- Name: flyway_schema_history; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.flyway_schema_history (
    installed_rank integer NOT NULL,
    version character varying(50),
    description character varying(200) NOT NULL,
    type character varying(20) NOT NULL,
    script character varying(1000) NOT NULL,
    checksum integer,
    installed_by character varying(100) NOT NULL,
    installed_on timestamp without time zone DEFAULT now() NOT NULL,
    execution_time integer NOT NULL,
    success boolean NOT NULL
);


--
-- Name: historial_alerta; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.historial_alerta (
    id_historial_alerta bigint NOT NULL,
    id_alerta bigint NOT NULL,
    estado_anterior character varying(16),
    estado_nuevo character varying(16) NOT NULL,
    motivo character varying(48) NOT NULL,
    fecha_cambio_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    id_lectura_evidencia bigint,
    version_destino integer NOT NULL,
    CONSTRAINT ck_historial_inicial CHECK ((((version_destino = 0) AND (estado_anterior IS NULL)) OR ((version_destino > 0) AND (estado_anterior IS NOT NULL) AND ((estado_anterior)::text <> (estado_nuevo)::text)))),
    CONSTRAINT historial_alerta_estado_nuevo_check CHECK (((estado_nuevo)::text = ANY (ARRAY[('PROGRAMADA'::character varying)::text, ('PROXIMA'::character varying)::text, ('PENDIENTE'::character varying)::text, ('VENCIDA'::character varying)::text, ('ANULADA'::character varying)::text, ('REALIZADA'::character varying)::text]))),
    CONSTRAINT historial_alerta_motivo_check CHECK ((length(btrim((motivo)::text)) > 0)),
    CONSTRAINT historial_alerta_version_destino_check CHECK ((version_destino >= 0))
);


--
-- Name: historial_alerta_id_historial_alerta_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.historial_alerta ALTER COLUMN id_historial_alerta ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.historial_alerta_id_historial_alerta_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: intento_login_fallido; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.intento_login_fallido (
    id_intento bigint NOT NULL,
    id_usuario bigint NOT NULL,
    ocurrido_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL
);


--
-- Name: intento_login_fallido_id_intento_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.intento_login_fallido ALTER COLUMN id_intento ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.intento_login_fallido_id_intento_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: intento_verificacion; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.intento_verificacion (
    id_operacion uuid NOT NULL,
    id_solicitud uuid NOT NULL,
    finalidad character varying(16) NOT NULL,
    accion character varying(12) NOT NULL,
    id_emision uuid,
    huella_solicitud bytea NOT NULL,
    clave_huella_version smallint NOT NULL,
    resultado character varying(40) NOT NULL,
    http_status smallint NOT NULL,
    revision_resultado bigint NOT NULL,
    fallo_contabilizado boolean DEFAULT false NOT NULL,
    bloqueo_hasta_resultado_utc timestamp with time zone,
    ocurrido_utc timestamp with time zone NOT NULL,
    CONSTRAINT intento_verificacion_accion_check CHECK (((accion)::text = ANY (ARRAY[('EMITIR'::character varying)::text, ('CANCELAR'::character varying)::text, ('ABANDONAR'::character varying)::text, ('COMPLETAR'::character varying)::text]))),
    CONSTRAINT intento_verificacion_check CHECK ((((accion)::text <> ALL (ARRAY[('EMITIR'::character varying)::text, ('COMPLETAR'::character varying)::text])) OR (id_emision IS NOT NULL))),
    CONSTRAINT intento_verificacion_check1 CHECK ((fallo_contabilizado = ((resultado)::text = ANY (ARRAY[('CODIGO_INCORRECTO'::character varying)::text, ('BLOQUEO_INICIADO'::character varying)::text])))),
    CONSTRAINT intento_verificacion_check2 CHECK (((NOT fallo_contabilizado) OR ((accion)::text = 'COMPLETAR'::text))),
    CONSTRAINT intento_verificacion_finalidad_check CHECK (((finalidad)::text = 'REGISTRO'::text)),
    CONSTRAINT intento_verificacion_http_status_check CHECK (((http_status >= 200) AND (http_status <= 499))),
    CONSTRAINT intento_verificacion_huella_solicitud_check CHECK ((octet_length(huella_solicitud) = 32)),
    CONSTRAINT intento_verificacion_resultado_check CHECK (((resultado)::text = ANY (ARRAY[('EMISION_CREADA'::character varying)::text, ('CANCELACION_CONFIRMADA'::character varying)::text, ('ABANDONO_CONFIRMADO'::character varying)::text, ('CUENTA_CREADA'::character varying)::text, ('CODIGO_INCORRECTO'::character varying)::text, ('BLOQUEO_INICIADO'::character varying)::text]))),
    CONSTRAINT intento_verificacion_revision_resultado_check CHECK ((revision_resultado >= 0))
);


--
-- Name: lectura_kilometraje; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.lectura_kilometraje (
    id_lectura_km bigint NOT NULL,
    id_vehiculo bigint NOT NULL,
    valor_km numeric(9,2) NOT NULL,
    origen character varying(24) NOT NULL,
    fecha_lectura_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    id_operacion uuid NOT NULL,
    CONSTRAINT lectura_kilometraje_origen_check CHECK (((origen)::text = ANY (ARRAY[('INICIAL'::character varying)::text, ('ACTUALIZACION'::character varying)::text]))),
    CONSTRAINT lectura_kilometraje_valor_km_check CHECK (((valor_km > (0)::numeric) AND (valor_km <= 9999999.99)))
);


--
-- Name: lectura_kilometraje_id_lectura_km_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.lectura_kilometraje ALTER COLUMN id_lectura_km ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.lectura_kilometraje_id_lectura_km_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: mantenimiento; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.mantenimiento (
    id_mantenimiento bigint NOT NULL,
    id_vehiculo bigint NOT NULL,
    id_tipo_mantenimiento bigint NOT NULL,
    km_servicio integer NOT NULL,
    fecha_servicio date NOT NULL,
    origen_km_servicio character varying(30) NOT NULL,
    id_lectura_km_referencia bigint,
    costo_total numeric(12,2),
    servicio_otro character varying(160),
    estado character varying(16) DEFAULT 'REALIZADO'::character varying NOT NULL,
    descripcion text,
    proxima_fecha_sugerida date,
    proximo_km_sugerido integer,
    nombre_taller character varying(160),
    anulado_utc timestamp with time zone,
    id_taller bigint,
    CONSTRAINT ck_mantenimiento_fecha_recomendada CHECK (((proxima_fecha_sugerida IS NULL) OR (proxima_fecha_sugerida > fecha_servicio))),
    CONSTRAINT ck_mantenimiento_km_recomendado CHECK (((proximo_km_sugerido IS NULL) OR (proximo_km_sugerido > km_servicio))),
    CONSTRAINT ck_mantenimiento_lectura_condicional CHECK (((((origen_km_servicio)::text = 'LECTURA'::text) AND (id_lectura_km_referencia IS NOT NULL)) OR (((origen_km_servicio)::text = 'HISTORICO_MANUAL'::text) AND (id_lectura_km_referencia IS NULL)))),
    CONSTRAINT mantenimiento_costo_total_check CHECK ((costo_total >= (0)::numeric)),
    CONSTRAINT mantenimiento_estado_check CHECK (((estado)::text = ANY (ARRAY[('REALIZADO'::character varying)::text, ('ANULADO'::character varying)::text]))),
    CONSTRAINT mantenimiento_km_servicio_check CHECK ((km_servicio > 0)),
    CONSTRAINT mantenimiento_origen_km_servicio_check CHECK (((origen_km_servicio)::text = ANY (ARRAY[('LECTURA'::character varying)::text, ('HISTORICO_MANUAL'::character varying)::text])))
);


--
-- Name: mantenimiento_id_mantenimiento_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.mantenimiento ALTER COLUMN id_mantenimiento ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.mantenimiento_id_mantenimiento_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: mantenimiento_repuesto; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.mantenimiento_repuesto (
    id_mantenimiento bigint NOT NULL,
    id_repuesto bigint NOT NULL,
    nombre_snapshot character varying(140) NOT NULL,
    cantidad integer NOT NULL,
    precio_unitario numeric(12,2),
    CONSTRAINT mantenimiento_repuesto_cantidad_check CHECK ((cantidad > 0)),
    CONSTRAINT mantenimiento_repuesto_nombre_snapshot_check CHECK ((length(btrim((nombre_snapshot)::text)) > 0)),
    CONSTRAINT mantenimiento_repuesto_precio_unitario_check CHECK ((precio_unitario >= (0)::numeric))
);


--
-- Name: notificacion; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.notificacion (
    id_notificacion bigint NOT NULL,
    id_usuario bigint NOT NULL,
    categoria character varying(24) NOT NULL,
    id_alerta bigint,
    id_vehiculo bigint,
    estado_gestion character varying(16) NOT NULL,
    leida boolean DEFAULT false NOT NULL,
    titulo character varying(160) NOT NULL,
    cuerpo character varying(320) NOT NULL,
    destino character varying(48) DEFAULT 'DETALLE_ALERTA'::character varying NOT NULL,
    fecha_emision_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    fecha_actualizacion_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    CONSTRAINT ck_notificacion_alerta_vehiculo CHECK (((id_alerta IS NULL) OR (id_vehiculo IS NOT NULL))),
    CONSTRAINT ck_notificacion_licencia_sin_vehiculo CHECK ((((categoria)::text <> 'LICENCIA'::text) OR (id_vehiculo IS NULL))),
    CONSTRAINT notificacion_categoria_check CHECK (((categoria)::text = ANY (ARRAY[('MANTENIMIENTO'::character varying)::text, ('SOAT'::character varying)::text, ('KILOMETRAJE'::character varying)::text, ('LICENCIA'::character varying)::text]))),
    CONSTRAINT notificacion_estado_gestion_check CHECK (((estado_gestion)::text = ANY (ARRAY[('PENDIENTE'::character varying)::text, ('ATENDIDA'::character varying)::text, ('CERRADA'::character varying)::text])))
);


--
-- Name: notificacion_id_notificacion_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.notificacion ALTER COLUMN id_notificacion ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.notificacion_id_notificacion_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: operacion_idempotente; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.operacion_idempotente (
    id_operacion uuid NOT NULL,
    id_usuario bigint NOT NULL,
    tipo_operacion character varying(32) NOT NULL,
    hash_solicitud character(64) NOT NULL,
    estado character varying(20) DEFAULT 'EN_PROCESO'::character varying NOT NULL,
    respuesta_json jsonb,
    creado_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    CONSTRAINT ck_operacion_confirmada_respuesta CHECK ((((estado)::text <> 'CONFIRMADA'::text) OR (respuesta_json IS NOT NULL))),
    CONSTRAINT operacion_idempotente_estado_check CHECK (((estado)::text = ANY (ARRAY[('EN_PROCESO'::character varying)::text, ('CONFIRMADA'::character varying)::text]))),
    CONSTRAINT operacion_idempotente_hash_solicitud_check CHECK ((hash_solicitud ~ '^[a-f0-9]{64}$'::text)),
    CONSTRAINT operacion_idempotente_tipo_operacion_check CHECK (((tipo_operacion)::text = ANY (ARRAY[('REGISTRAR_VEHICULO'::character varying)::text, ('ACTUALIZAR_KM'::character varying)::text, ('CORREGIR_KM'::character varying)::text, ('REGISTRAR_MANTENIMIENTO'::character varying)::text, ('PROGRAMAR_ALERTA'::character varying)::text, ('ANULAR_ALERTA'::character varying)::text])))
);


--
-- Name: operacion_verificacion; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.operacion_verificacion (
    id_operacion uuid NOT NULL,
    finalidad character varying(16) NOT NULL,
    id_control_origen uuid NOT NULL,
    tipo_origen character varying(8) DEFAULT 'ORIGEN'::character varying NOT NULL,
    secreto_hash bytea NOT NULL,
    estado character varying(12) NOT NULL,
    revision bigint DEFAULT 0 NOT NULL,
    usuario_contexto bigint,
    usuario_resultado bigint,
    creada_utc timestamp with time zone NOT NULL,
    expira_utc timestamp with time zone NOT NULL,
    completada_utc timestamp with time zone,
    retener_hasta_utc timestamp with time zone NOT NULL,
    CONSTRAINT operacion_verificacion_check CHECK ((expira_utc = (creada_utc + '24:00:00'::interval))),
    CONSTRAINT operacion_verificacion_check1 CHECK ((retener_hasta_utc = (expira_utc + '48:00:00'::interval))),
    CONSTRAINT operacion_verificacion_check2 CHECK (((((estado)::text = 'COMPLETADA'::text) AND (usuario_resultado IS NOT NULL) AND (completada_utc IS NOT NULL)) OR (((estado)::text <> 'COMPLETADA'::text) AND (usuario_resultado IS NULL) AND (completada_utc IS NULL)))),
    CONSTRAINT operacion_verificacion_estado_check CHECK (((estado)::text = ANY (ARRAY[('ABIERTA'::character varying)::text, ('COMPLETADA'::character varying)::text, ('CANCELADA'::character varying)::text, ('EXPIRADA'::character varying)::text]))),
    CONSTRAINT operacion_verificacion_finalidad_check CHECK (((finalidad)::text = 'REGISTRO'::text)),
    CONSTRAINT operacion_verificacion_revision_check CHECK ((revision >= 0)),
    CONSTRAINT operacion_verificacion_secreto_hash_check CHECK ((octet_length(secreto_hash) = 32)),
    CONSTRAINT operacion_verificacion_tipo_origen_check CHECK (((tipo_origen)::text = 'ORIGEN'::text)),
    CONSTRAINT operacion_verificacion_usuario_contexto_check CHECK ((usuario_contexto IS NULL))
);


--
-- Name: outbox_push; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.outbox_push (
    id_outbox bigint NOT NULL,
    id_usuario bigint NOT NULL,
    id_alerta bigint,
    id_notificacion bigint,
    categoria character varying(24) NOT NULL,
    titulo character varying(160) NOT NULL,
    cuerpo character varying(320) NOT NULL,
    destino character varying(48) DEFAULT 'DETALLE_ALERTA'::character varying NOT NULL,
    estado character varying(16) DEFAULT 'PENDIENTE'::character varying NOT NULL,
    intentos integer DEFAULT 0 NOT NULL,
    ultimo_error character varying(240),
    creado_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    actualizado_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    CONSTRAINT outbox_push_categoria_check CHECK (((categoria)::text = ANY ((ARRAY['MANTENIMIENTO'::character varying, 'SOAT'::character varying, 'KILOMETRAJE'::character varying, 'LICENCIA'::character varying])::text[]))),
    CONSTRAINT outbox_push_estado_check CHECK (((estado)::text = ANY ((ARRAY['PENDIENTE'::character varying, 'ENVIADO'::character varying, 'OMITIDO'::character varying, 'ERROR'::character varying])::text[])))
);


--
-- Name: outbox_push_id_outbox_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.outbox_push ALTER COLUMN id_outbox ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.outbox_push_id_outbox_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: plan; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.plan (
    id_plan bigint NOT NULL,
    codigo character varying(20) NOT NULL,
    nombre character varying(60) NOT NULL,
    max_vehiculos_registrados integer NOT NULL,
    activo boolean DEFAULT true NOT NULL,
    CONSTRAINT plan_codigo_check CHECK (((codigo)::text = ANY (ARRAY[('FREE'::character varying)::text, ('PREMIUM'::character varying)::text]))),
    CONSTRAINT plan_max_vehiculos_registrados_check CHECK ((max_vehiculos_registrados > 0)),
    CONSTRAINT plan_nombre_check CHECK ((length(btrim((nombre)::text)) > 0))
);


--
-- Name: plan_id_plan_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.plan ALTER COLUMN id_plan ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.plan_id_plan_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: preferencia_notificacion; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.preferencia_notificacion (
    id_usuario bigint NOT NULL,
    mantenimiento_on boolean DEFAULT true NOT NULL,
    soat_on boolean DEFAULT true NOT NULL,
    kilometraje_on boolean DEFAULT true NOT NULL,
    permiso_dispositivo character varying(24) DEFAULT 'NO_SOLICITADO'::character varying NOT NULL,
    CONSTRAINT preferencia_notificacion_permiso_dispositivo_check CHECK (((permiso_dispositivo)::text = ANY (ARRAY[('NO_SOLICITADO'::character varying)::text, ('CONCEDIDO'::character varying)::text, ('DENEGADO'::character varying)::text])))
);


--
-- Name: repuesto; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.repuesto (
    id_repuesto bigint NOT NULL,
    id_usuario bigint NOT NULL,
    nombre character varying(140) NOT NULL,
    marca character varying(120),
    CONSTRAINT repuesto_nombre_check CHECK ((length(btrim((nombre)::text)) > 0))
);


--
-- Name: repuesto_id_repuesto_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.repuesto ALTER COLUMN id_repuesto ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.repuesto_id_repuesto_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: sesion; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.sesion (
    id_sesion bigint NOT NULL,
    id_usuario bigint NOT NULL,
    id_instalacion uuid NOT NULL,
    refresh_token_hash character(64) NOT NULL,
    estado_sesion character varying(16) DEFAULT 'VIGENTE'::character varying NOT NULL,
    expira_utc timestamp with time zone NOT NULL,
    revocada_utc timestamp with time zone,
    ultimo_acceso_utc timestamp with time zone,
    CONSTRAINT ck_sesion_revocacion CHECK ((((estado_sesion)::text <> 'REVOCADA'::text) OR (revocada_utc IS NOT NULL))),
    CONSTRAINT sesion_estado_sesion_check CHECK (((estado_sesion)::text = ANY (ARRAY[('VIGENTE'::character varying)::text, ('REVOCADA'::character varying)::text, ('EXPIRADA'::character varying)::text]))),
    CONSTRAINT sesion_refresh_token_hash_check CHECK ((refresh_token_hash ~ '^[a-f0-9]{64}$'::text))
);


--
-- Name: sesion_id_sesion_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.sesion ALTER COLUMN id_sesion ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.sesion_id_sesion_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: suscripcion; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.suscripcion (
    id_suscripcion bigint NOT NULL,
    id_usuario bigint NOT NULL,
    id_plan bigint NOT NULL,
    estado character varying(16) NOT NULL,
    inicio_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    fin_utc timestamp with time zone,
    CONSTRAINT ck_suscripcion_fechas CHECK (((fin_utc IS NULL) OR (fin_utc >= inicio_utc))),
    CONSTRAINT suscripcion_estado_check CHECK (((estado)::text = ANY (ARRAY[('ACTIVA'::character varying)::text, ('VENCIDA'::character varying)::text])))
);


--
-- Name: suscripcion_id_suscripcion_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.suscripcion ALTER COLUMN id_suscripcion ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.suscripcion_id_suscripcion_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: taller; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.taller (
    id_taller bigint NOT NULL,
    id_usuario bigint NOT NULL,
    nombre character varying(140) NOT NULL,
    telefono character varying(30),
    correo character varying(254),
    direccion character varying(200),
    notas character varying(500),
    estado character varying(16) DEFAULT 'ACTIVO'::character varying NOT NULL,
    favorito boolean DEFAULT false NOT NULL,
    version_fila integer DEFAULT 0 NOT NULL,
    creado_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    CONSTRAINT ck_taller_favorito_solo_activo CHECK (((NOT favorito) OR ((estado)::text = 'ACTIVO'::text))),
    CONSTRAINT taller_estado_check CHECK (((estado)::text = ANY (ARRAY[('ACTIVO'::character varying)::text, ('INACTIVO'::character varying)::text]))),
    CONSTRAINT taller_nombre_check CHECK ((length(btrim((nombre)::text)) > 0)),
    CONSTRAINT taller_version_fila_check CHECK ((version_fila >= 0))
);


--
-- Name: taller_id_taller_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.taller ALTER COLUMN id_taller ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.taller_id_taller_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tipo_aceite; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.tipo_aceite (
    id_tipo_aceite bigint NOT NULL,
    codigo character varying(50) NOT NULL,
    nombre character varying(100) NOT NULL
);


--
-- Name: tipo_aceite_id_tipo_aceite_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.tipo_aceite ALTER COLUMN id_tipo_aceite ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.tipo_aceite_id_tipo_aceite_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tipo_mantenimiento; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.tipo_mantenimiento (
    id_tipo_mantenimiento bigint NOT NULL,
    codigo character varying(50) NOT NULL,
    nombre character varying(120) NOT NULL,
    activo boolean DEFAULT true NOT NULL
);


--
-- Name: tipo_mantenimiento_id_tipo_mantenimiento_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.tipo_mantenimiento ALTER COLUMN id_tipo_mantenimiento ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.tipo_mantenimiento_id_tipo_mantenimiento_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tipo_motor; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.tipo_motor (
    id_tipo_motor bigint NOT NULL,
    codigo character varying(50) NOT NULL,
    nombre character varying(100) NOT NULL,
    es_electrico boolean DEFAULT false NOT NULL
);


--
-- Name: tipo_motor_id_tipo_motor_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.tipo_motor ALTER COLUMN id_tipo_motor ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.tipo_motor_id_tipo_motor_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: uso_vehiculo; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.uso_vehiculo (
    codigo character varying(30) NOT NULL,
    nombre character varying(80) NOT NULL,
    CONSTRAINT uso_vehiculo_nombre_check CHECK ((length(btrim((nombre)::text)) > 0))
);


--
-- Name: usuario; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.usuario (
    id_usuario bigint NOT NULL,
    correo character varying(254) NOT NULL,
    password_hash character varying(255) NOT NULL,
    estado_cuenta character varying(24) DEFAULT 'ACTIVA'::character varying NOT NULL,
    fecha_registro_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    nombre character varying(100) NOT NULL,
    apellido character varying(100) NOT NULL,
    fecha_nacimiento date NOT NULL,
    consentimiento_privacidad_fecha_utc timestamp with time zone NOT NULL,
    consentimiento_privacidad_version character varying(40) NOT NULL,
    codigo_rol character varying(32) DEFAULT 'USUARIO'::character varying NOT NULL,
    login_bloqueo_hasta_utc timestamp with time zone,
    login_fallos_desde_utc timestamp with time zone,
    correo_verificado_utc timestamp with time zone,
    CONSTRAINT usuario_apellido_check CHECK (((length(btrim((apellido)::text)) >= 2) AND (length(btrim((apellido)::text)) <= 100))),
    CONSTRAINT usuario_codigo_rol_check CHECK (((codigo_rol)::text = 'USUARIO'::text)),
    CONSTRAINT usuario_consentimiento_privacidad_version_check CHECK ((length(btrim((consentimiento_privacidad_version)::text)) > 0)),
    CONSTRAINT usuario_correo_check CHECK (((length(btrim((correo)::text)) >= 5) AND (length(btrim((correo)::text)) <= 254) AND ((correo)::text = btrim((correo)::text)))),
    CONSTRAINT usuario_estado_cuenta_check CHECK (((estado_cuenta)::text = ANY (ARRAY[('ACTIVA'::character varying)::text, ('SUSPENDIDA'::character varying)::text, ('PENDIENTE_ELIMINACION'::character varying)::text]))),
    CONSTRAINT usuario_nombre_check CHECK (((length(btrim((nombre)::text)) >= 2) AND (length(btrim((nombre)::text)) <= 100))),
    CONSTRAINT usuario_password_hash_check CHECK ((length(btrim((password_hash)::text)) > 15))
);


--
-- Name: usuario_id_usuario_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.usuario ALTER COLUMN id_usuario ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.usuario_id_usuario_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: vehiculo; Type: TABLE; Schema: mycar; Owner: -
--

CREATE TABLE mycar.vehiculo (
    id_vehiculo bigint NOT NULL,
    id_usuario bigint NOT NULL,
    placa character varying(6) NOT NULL,
    numero_vin character(17),
    marca character varying(100) NOT NULL,
    modelo character varying(100) NOT NULL,
    uso_vehiculo_codigo character varying(30) NOT NULL,
    anio_fabricacion integer NOT NULL,
    color character varying(80) NOT NULL,
    id_tipo_motor bigint NOT NULL,
    tipo_motor_otro character varying(100),
    id_combustible bigint,
    combustible_otro character varying(100),
    id_tipo_aceite bigint,
    tipo_aceite_otro character varying(100),
    numero_serie character varying(80),
    numero_motor character varying(80),
    estado_vehiculo character varying(16) DEFAULT 'ACTIVO'::character varying NOT NULL,
    es_principal boolean DEFAULT false NOT NULL,
    version_km integer DEFAULT 0 NOT NULL,
    creado_utc timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    CONSTRAINT ck_vehiculo_numero_motor_formato CHECK (((numero_motor IS NULL) OR ((((numero_motor)::text COLLATE "C") ~ '^[A-Z0-9 -]{5,15}$'::text) AND (btrim((numero_motor)::text) <> ''::text)))),
    CONSTRAINT ck_vehiculo_numero_serie_formato CHECK (((numero_serie IS NULL) OR (((numero_serie)::text COLLATE "C") ~ '^[A-Z0-9]{6,80}$'::text))),
    CONSTRAINT ck_vehiculo_placa_formato CHECK ((((placa)::text COLLATE "C") ~ '^(?:[A-Z][0-9][A-Z][0-9]{3}|[A-Z]{3}[0-9]{3})$'::text)),
    CONSTRAINT ck_vehiculo_vin_formato CHECK (((numero_vin IS NULL) OR (((numero_vin)::text COLLATE "C") ~ '^[A-HJ-NPR-Z0-9]{17}$'::text))),
    CONSTRAINT ck_vin_si_presente CHECK (((numero_vin IS NULL) OR (length(btrim((numero_vin)::text)) = 17))),
    CONSTRAINT vehiculo_anio_fabricacion_check CHECK ((anio_fabricacion > 0)),
    CONSTRAINT vehiculo_color_check CHECK ((length(btrim((color)::text)) > 0)),
    CONSTRAINT vehiculo_estado_vehiculo_check CHECK (((estado_vehiculo)::text = ANY (ARRAY[('ACTIVO'::character varying)::text, ('INACTIVO'::character varying)::text]))),
    CONSTRAINT vehiculo_marca_check CHECK ((length(btrim((marca)::text)) > 0)),
    CONSTRAINT vehiculo_modelo_check CHECK ((length(btrim((modelo)::text)) > 0)),
    CONSTRAINT vehiculo_version_km_check CHECK ((version_km >= 0))
);


--
-- Name: vehiculo_id_vehiculo_seq; Type: SEQUENCE; Schema: mycar; Owner: -
--

ALTER TABLE mycar.vehiculo ALTER COLUMN id_vehiculo ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME mycar.vehiculo_id_vehiculo_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: codigo_recuperacion id_codigo; Type: DEFAULT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.codigo_recuperacion ALTER COLUMN id_codigo SET DEFAULT nextval('mycar.codigo_recuperacion_id_codigo_seq'::regclass);


--
-- Name: alerta alerta_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.alerta
    ADD CONSTRAINT alerta_pkey PRIMARY KEY (id_alerta);


--
-- Name: codigo_recuperacion codigo_recuperacion_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.codigo_recuperacion
    ADD CONSTRAINT codigo_recuperacion_pkey PRIMARY KEY (id_codigo);


--
-- Name: combustible combustible_codigo_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.combustible
    ADD CONSTRAINT combustible_codigo_key UNIQUE (codigo);


--
-- Name: combustible combustible_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.combustible
    ADD CONSTRAINT combustible_pkey PRIMARY KEY (id_combustible);


--
-- Name: config_recordatorio_km config_recordatorio_km_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.config_recordatorio_km
    ADD CONSTRAINT config_recordatorio_km_pkey PRIMARY KEY (id_vehiculo);


--
-- Name: config_recordatorio_km_usuario config_recordatorio_km_usuario_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.config_recordatorio_km_usuario
    ADD CONSTRAINT config_recordatorio_km_usuario_pkey PRIMARY KEY (id_usuario);


--
-- Name: control_verificacion control_verificacion_finalidad_tipo_clave_sujeto_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.control_verificacion
    ADD CONSTRAINT control_verificacion_finalidad_tipo_clave_sujeto_key UNIQUE (finalidad, tipo, clave_sujeto);


--
-- Name: control_verificacion control_verificacion_id_control_finalidad_tipo_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.control_verificacion
    ADD CONSTRAINT control_verificacion_id_control_finalidad_tipo_key UNIQUE (id_control, finalidad, tipo);


--
-- Name: control_verificacion control_verificacion_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.control_verificacion
    ADD CONSTRAINT control_verificacion_pkey PRIMARY KEY (id_control);


--
-- Name: correccion_lectura_kilometraje correccion_lectura_kilometraje_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.correccion_lectura_kilometraje
    ADD CONSTRAINT correccion_lectura_kilometraje_pkey PRIMARY KEY (id_correccion);


--
-- Name: dispositivo_push dispositivo_push_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.dispositivo_push
    ADD CONSTRAINT dispositivo_push_pkey PRIMARY KEY (id_dispositivo_push);


--
-- Name: emision_codigo emision_codigo_id_emision_id_operacion_finalidad_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.emision_codigo
    ADD CONSTRAINT emision_codigo_id_emision_id_operacion_finalidad_key UNIQUE (id_emision, id_operacion, finalidad);


--
-- Name: emision_codigo emision_codigo_id_operacion_finalidad_generacion_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.emision_codigo
    ADD CONSTRAINT emision_codigo_id_operacion_finalidad_generacion_key UNIQUE (id_operacion, finalidad, generacion);


--
-- Name: emision_codigo emision_codigo_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.emision_codigo
    ADD CONSTRAINT emision_codigo_pkey PRIMARY KEY (id_emision);


--
-- Name: emision_codigo emision_codigo_proveedor_clave_idempotencia_proveedor_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.emision_codigo
    ADD CONSTRAINT emision_codigo_proveedor_clave_idempotencia_proveedor_key UNIQUE (proveedor, clave_idempotencia_proveedor);


--
-- Name: flyway_schema_history flyway_schema_history_pk; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.flyway_schema_history
    ADD CONSTRAINT flyway_schema_history_pk PRIMARY KEY (installed_rank);


--
-- Name: historial_alerta historial_alerta_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.historial_alerta
    ADD CONSTRAINT historial_alerta_pkey PRIMARY KEY (id_historial_alerta);


--
-- Name: intento_login_fallido intento_login_fallido_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.intento_login_fallido
    ADD CONSTRAINT intento_login_fallido_pkey PRIMARY KEY (id_intento);


--
-- Name: intento_verificacion intento_verificacion_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.intento_verificacion
    ADD CONSTRAINT intento_verificacion_pkey PRIMARY KEY (id_operacion, id_solicitud);


--
-- Name: lectura_kilometraje lectura_kilometraje_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.lectura_kilometraje
    ADD CONSTRAINT lectura_kilometraje_pkey PRIMARY KEY (id_lectura_km);


--
-- Name: mantenimiento mantenimiento_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.mantenimiento
    ADD CONSTRAINT mantenimiento_pkey PRIMARY KEY (id_mantenimiento);


--
-- Name: mantenimiento_repuesto mantenimiento_repuesto_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.mantenimiento_repuesto
    ADD CONSTRAINT mantenimiento_repuesto_pkey PRIMARY KEY (id_mantenimiento, id_repuesto);


--
-- Name: notificacion notificacion_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.notificacion
    ADD CONSTRAINT notificacion_pkey PRIMARY KEY (id_notificacion);


--
-- Name: operacion_idempotente operacion_idempotente_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.operacion_idempotente
    ADD CONSTRAINT operacion_idempotente_pkey PRIMARY KEY (id_operacion);


--
-- Name: operacion_verificacion operacion_verificacion_id_operacion_finalidad_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.operacion_verificacion
    ADD CONSTRAINT operacion_verificacion_id_operacion_finalidad_key UNIQUE (id_operacion, finalidad);


--
-- Name: operacion_verificacion operacion_verificacion_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.operacion_verificacion
    ADD CONSTRAINT operacion_verificacion_pkey PRIMARY KEY (id_operacion);


--
-- Name: outbox_push outbox_push_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.outbox_push
    ADD CONSTRAINT outbox_push_pkey PRIMARY KEY (id_outbox);


--
-- Name: plan plan_codigo_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.plan
    ADD CONSTRAINT plan_codigo_key UNIQUE (codigo);


--
-- Name: plan plan_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.plan
    ADD CONSTRAINT plan_pkey PRIMARY KEY (id_plan);


--
-- Name: preferencia_notificacion preferencia_notificacion_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.preferencia_notificacion
    ADD CONSTRAINT preferencia_notificacion_pkey PRIMARY KEY (id_usuario);


--
-- Name: repuesto repuesto_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.repuesto
    ADD CONSTRAINT repuesto_pkey PRIMARY KEY (id_repuesto);


--
-- Name: sesion sesion_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.sesion
    ADD CONSTRAINT sesion_pkey PRIMARY KEY (id_sesion);


--
-- Name: sesion sesion_refresh_token_hash_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.sesion
    ADD CONSTRAINT sesion_refresh_token_hash_key UNIQUE (refresh_token_hash);


--
-- Name: suscripcion suscripcion_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.suscripcion
    ADD CONSTRAINT suscripcion_pkey PRIMARY KEY (id_suscripcion);


--
-- Name: taller taller_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.taller
    ADD CONSTRAINT taller_pkey PRIMARY KEY (id_taller);


--
-- Name: tipo_aceite tipo_aceite_codigo_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.tipo_aceite
    ADD CONSTRAINT tipo_aceite_codigo_key UNIQUE (codigo);


--
-- Name: tipo_aceite tipo_aceite_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.tipo_aceite
    ADD CONSTRAINT tipo_aceite_pkey PRIMARY KEY (id_tipo_aceite);


--
-- Name: tipo_mantenimiento tipo_mantenimiento_codigo_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.tipo_mantenimiento
    ADD CONSTRAINT tipo_mantenimiento_codigo_key UNIQUE (codigo);


--
-- Name: tipo_mantenimiento tipo_mantenimiento_nombre_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.tipo_mantenimiento
    ADD CONSTRAINT tipo_mantenimiento_nombre_key UNIQUE (nombre);


--
-- Name: tipo_mantenimiento tipo_mantenimiento_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.tipo_mantenimiento
    ADD CONSTRAINT tipo_mantenimiento_pkey PRIMARY KEY (id_tipo_mantenimiento);


--
-- Name: tipo_motor tipo_motor_codigo_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.tipo_motor
    ADD CONSTRAINT tipo_motor_codigo_key UNIQUE (codigo);


--
-- Name: tipo_motor tipo_motor_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.tipo_motor
    ADD CONSTRAINT tipo_motor_pkey PRIMARY KEY (id_tipo_motor);


--
-- Name: correccion_lectura_kilometraje uq_correccion_operacion; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.correccion_lectura_kilometraje
    ADD CONSTRAINT uq_correccion_operacion UNIQUE (id_operacion);


--
-- Name: dispositivo_push uq_dispositivo_push_instalacion; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.dispositivo_push
    ADD CONSTRAINT uq_dispositivo_push_instalacion UNIQUE (id_instalacion);


--
-- Name: historial_alerta uq_historial_alerta_version; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.historial_alerta
    ADD CONSTRAINT uq_historial_alerta_version UNIQUE (id_alerta, version_destino);


--
-- Name: lectura_kilometraje uq_lectura_id_operacion; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.lectura_kilometraje
    ADD CONSTRAINT uq_lectura_id_operacion UNIQUE (id_operacion);


--
-- Name: lectura_kilometraje uq_lectura_id_vehiculo; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.lectura_kilometraje
    ADD CONSTRAINT uq_lectura_id_vehiculo UNIQUE (id_lectura_km, id_vehiculo);


--
-- Name: mantenimiento uq_mantenimiento_id_vehiculo; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.mantenimiento
    ADD CONSTRAINT uq_mantenimiento_id_vehiculo UNIQUE (id_mantenimiento, id_vehiculo);


--
-- Name: outbox_push uq_outbox_push_idempotencia; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.outbox_push
    ADD CONSTRAINT uq_outbox_push_idempotencia UNIQUE (id_usuario, id_alerta, categoria, destino);


--
-- Name: repuesto uq_repuesto_id_propietario; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.repuesto
    ADD CONSTRAINT uq_repuesto_id_propietario UNIQUE (id_repuesto, id_usuario);


--
-- Name: vehiculo uq_vehiculo_id_propietario; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.vehiculo
    ADD CONSTRAINT uq_vehiculo_id_propietario UNIQUE (id_vehiculo, id_usuario);


--
-- Name: uso_vehiculo uso_vehiculo_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.uso_vehiculo
    ADD CONSTRAINT uso_vehiculo_pkey PRIMARY KEY (codigo);


--
-- Name: usuario usuario_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.usuario
    ADD CONSTRAINT usuario_pkey PRIMARY KEY (id_usuario);


--
-- Name: vehiculo vehiculo_numero_vin_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.vehiculo
    ADD CONSTRAINT vehiculo_numero_vin_key UNIQUE (numero_vin);


--
-- Name: vehiculo vehiculo_pkey; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.vehiculo
    ADD CONSTRAINT vehiculo_pkey PRIMARY KEY (id_vehiculo);


--
-- Name: vehiculo vehiculo_placa_key; Type: CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.vehiculo
    ADD CONSTRAINT vehiculo_placa_key UNIQUE (placa);


--
-- Name: flyway_schema_history_s_idx; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX flyway_schema_history_s_idx ON mycar.flyway_schema_history USING btree (success);


--
-- Name: ix_alerta_vehiculo_estado; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_alerta_vehiculo_estado ON mycar.alerta USING btree (id_vehiculo, estado, creada_utc DESC);


--
-- Name: ix_codigo_recuperacion_usuario_activo; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_codigo_recuperacion_usuario_activo ON mycar.codigo_recuperacion USING btree (id_usuario, estado) WHERE ((estado)::text = 'ACTIVO'::text);


--
-- Name: ix_control_bloqueo; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_control_bloqueo ON mycar.control_verificacion USING btree (bloqueo_hasta_utc);


--
-- Name: ix_control_uso; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_control_uso ON mycar.control_verificacion USING btree (ultimo_uso_utc);


--
-- Name: ix_correccion_lectura_fecha; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_correccion_lectura_fecha ON mycar.correccion_lectura_kilometraje USING btree (id_lectura_km, fecha_rectificacion_utc DESC);


--
-- Name: ix_dispositivo_push_usuario_activo; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_dispositivo_push_usuario_activo ON mycar.dispositivo_push USING btree (id_usuario) WHERE activo;


--
-- Name: ix_emision_cola; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_emision_cola ON mycar.emision_codigo USING btree (estado_envio, proximo_intento_utc);


--
-- Name: ix_emision_correo; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_emision_correo ON mycar.emision_codigo USING btree (id_control_correo, primer_despacho_utc);


--
-- Name: ix_emision_operacion; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_emision_operacion ON mycar.emision_codigo USING btree (id_operacion, primer_despacho_utc);


--
-- Name: ix_historial_alerta_eventos; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_historial_alerta_eventos ON mycar.historial_alerta USING btree (id_alerta, fecha_cambio_utc DESC);


--
-- Name: ix_intento_emision; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_intento_emision ON mycar.intento_verificacion USING btree (id_emision, ocurrido_utc);


--
-- Name: ix_intento_login_ventana; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_intento_login_ventana ON mycar.intento_login_fallido USING btree (id_usuario, ocurrido_utc DESC);


--
-- Name: ix_lectura_vehiculo_fecha; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_lectura_vehiculo_fecha ON mycar.lectura_kilometraje USING btree (id_vehiculo, fecha_lectura_utc DESC, id_lectura_km DESC);


--
-- Name: ix_mantenimiento_taller; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_mantenimiento_taller ON mycar.mantenimiento USING btree (id_taller) WHERE (id_taller IS NOT NULL);


--
-- Name: ix_mantenimiento_ultimo_por_tipo; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_mantenimiento_ultimo_por_tipo ON mycar.mantenimiento USING btree (id_vehiculo, id_tipo_mantenimiento, fecha_servicio DESC, id_mantenimiento DESC) WHERE ((estado)::text = 'REALIZADO'::text);


--
-- Name: ix_mantenimiento_vehiculo_fecha; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_mantenimiento_vehiculo_fecha ON mycar.mantenimiento USING btree (id_vehiculo, fecha_servicio DESC, id_mantenimiento DESC);


--
-- Name: ix_notificacion_bandeja; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_notificacion_bandeja ON mycar.notificacion USING btree (id_usuario, estado_gestion, categoria, fecha_emision_utc DESC);


--
-- Name: ix_notificacion_pendientes; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_notificacion_pendientes ON mycar.notificacion USING btree (id_usuario, fecha_emision_utc DESC) WHERE ((estado_gestion)::text = 'PENDIENTE'::text);


--
-- Name: ix_operacion_expira; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_operacion_expira ON mycar.operacion_verificacion USING btree (estado, expira_utc);


--
-- Name: ix_operacion_origen; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_operacion_origen ON mycar.operacion_verificacion USING btree (id_control_origen, creada_utc);


--
-- Name: ix_operacion_retener; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_operacion_retener ON mycar.operacion_verificacion USING btree (retener_hasta_utc);


--
-- Name: ix_operacion_usuario_tipo; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_operacion_usuario_tipo ON mycar.operacion_idempotente USING btree (id_usuario, tipo_operacion, creado_utc DESC);


--
-- Name: ix_outbox_push_pendiente; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_outbox_push_pendiente ON mycar.outbox_push USING btree (creado_utc) WHERE ((estado)::text = ANY ((ARRAY['PENDIENTE'::character varying, 'ERROR'::character varying])::text[]));


--
-- Name: ix_sesion_usuario_estado; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_sesion_usuario_estado ON mycar.sesion USING btree (id_usuario, estado_sesion);


--
-- Name: ix_suscripcion_usuario_historia; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_suscripcion_usuario_historia ON mycar.suscripcion USING btree (id_usuario, inicio_utc DESC);


--
-- Name: ix_taller_usuario_estado; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_taller_usuario_estado ON mycar.taller USING btree (id_usuario, estado, favorito DESC, nombre);


--
-- Name: ix_vehiculo_usuario_estado; Type: INDEX; Schema: mycar; Owner: -
--

CREATE INDEX ix_vehiculo_usuario_estado ON mycar.vehiculo USING btree (id_usuario, estado_vehiculo, es_principal DESC);


--
-- Name: uq_alerta_equivalente_activa; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_alerta_equivalente_activa ON mycar.alerta USING btree (id_vehiculo, firma_equivalencia) WHERE ((estado)::text = ANY (ARRAY[('PROGRAMADA'::character varying)::text, ('PROXIMA'::character varying)::text, ('PENDIENTE'::character varying)::text, ('VENCIDA'::character varying)::text]));


--
-- Name: uq_control_correo; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_control_correo ON mycar.control_verificacion USING btree (finalidad, correo_normalizado) WHERE ((tipo)::text = 'CORREO'::text);


--
-- Name: uq_dispositivo_push_token_activo; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_dispositivo_push_token_activo ON mycar.dispositivo_push USING btree (proveedor, token) WHERE activo;


--
-- Name: uq_emision_proveedor; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_emision_proveedor ON mycar.emision_codigo USING btree (proveedor, id_proveedor) WHERE (id_proveedor IS NOT NULL);


--
-- Name: uq_emision_vigente; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_emision_vigente ON mycar.emision_codigo USING btree (id_operacion) WHERE ((estado_codigo)::text = ANY (ARRAY[('RESERVADO'::character varying)::text, ('ACTIVO'::character varying)::text]));


--
-- Name: uq_historial_alerta_inicial; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_historial_alerta_inicial ON mycar.historial_alerta USING btree (id_alerta) WHERE (estado_anterior IS NULL);


--
-- Name: uq_lectura_inicial_por_vehiculo; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_lectura_inicial_por_vehiculo ON mycar.lectura_kilometraje USING btree (id_vehiculo) WHERE ((origen)::text = 'INICIAL'::text);


--
-- Name: uq_notificacion_usuario_alerta; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_notificacion_usuario_alerta ON mycar.notificacion USING btree (id_usuario, id_alerta) WHERE (id_alerta IS NOT NULL);


--
-- Name: uq_operacion_usuario_resultado; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_operacion_usuario_resultado ON mycar.operacion_verificacion USING btree (usuario_resultado) WHERE (usuario_resultado IS NOT NULL);


--
-- Name: uq_sesion_vigente_instalacion; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_sesion_vigente_instalacion ON mycar.sesion USING btree (id_usuario, id_instalacion) WHERE ((estado_sesion)::text = 'VIGENTE'::text);


--
-- Name: uq_suscripcion_activa_usuario; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_suscripcion_activa_usuario ON mycar.suscripcion USING btree (id_usuario) WHERE ((estado)::text = 'ACTIVA'::text);


--
-- Name: uq_taller_favorito_activo; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_taller_favorito_activo ON mycar.taller USING btree (id_usuario) WHERE (favorito AND ((estado)::text = 'ACTIVO'::text));


--
-- Name: uq_taller_nombre_activo; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_taller_nombre_activo ON mycar.taller USING btree (id_usuario, nombre) WHERE ((estado)::text = 'ACTIVO'::text);


--
-- Name: uq_usuario_correo_normalizado; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_usuario_correo_normalizado ON mycar.usuario USING btree (lower(btrim((correo)::text)));


--
-- Name: uq_vehiculo_principal_usuario; Type: INDEX; Schema: mycar; Owner: -
--

CREATE UNIQUE INDEX uq_vehiculo_principal_usuario ON mycar.vehiculo USING btree (id_usuario) WHERE es_principal;


--
-- Name: alerta tg_alerta_evidencia; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_alerta_evidencia BEFORE INSERT OR UPDATE ON mycar.alerta FOR EACH ROW EXECUTE FUNCTION mycar.tr_validar_evidencia_alerta();


--
-- Name: alerta tg_alerta_validar; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_alerta_validar BEFORE INSERT OR UPDATE ON mycar.alerta FOR EACH ROW EXECUTE FUNCTION mycar.tr_validar_alerta();


--
-- Name: historial_alerta tg_historial_evidencia; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_historial_evidencia BEFORE INSERT OR UPDATE ON mycar.historial_alerta FOR EACH ROW EXECUTE FUNCTION mycar.tr_historial_evidencia_vehiculo();


--
-- Name: historial_alerta tg_historial_no_mutar; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_historial_no_mutar BEFORE DELETE OR UPDATE ON mycar.historial_alerta FOR EACH ROW EXECUTE FUNCTION mycar.tr_historial_inmutable();


--
-- Name: historial_alerta tg_historial_version; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_historial_version BEFORE INSERT ON mycar.historial_alerta FOR EACH ROW EXECUTE FUNCTION mycar.tr_validar_version_historial();


--
-- Name: lectura_kilometraje tg_lectura_insert; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_lectura_insert BEFORE INSERT ON mycar.lectura_kilometraje FOR EACH ROW EXECUTE FUNCTION mycar.tr_validar_lectura();


--
-- Name: lectura_kilometraje tg_lectura_no_update; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_lectura_no_update BEFORE DELETE OR UPDATE ON mycar.lectura_kilometraje FOR EACH ROW EXECUTE FUNCTION mycar.tr_lectura_inmutable();


--
-- Name: mantenimiento_repuesto tg_mantenimiento_repuesto_prop; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_mantenimiento_repuesto_prop BEFORE INSERT OR UPDATE ON mycar.mantenimiento_repuesto FOR EACH ROW EXECUTE FUNCTION mycar.tr_repuesto_propietario();


--
-- Name: mantenimiento tg_mantenimiento_validar; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_mantenimiento_validar BEFORE INSERT OR UPDATE ON mycar.mantenimiento FOR EACH ROW EXECUTE FUNCTION mycar.tr_validar_mantenimiento();


--
-- Name: repuesto tg_repuesto_propietario_inmutable; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_repuesto_propietario_inmutable BEFORE UPDATE OF id_usuario ON mycar.repuesto FOR EACH ROW EXECUTE FUNCTION mycar.tr_repuesto_propietario_inmutable();


--
-- Name: mantenimiento tg_rf21_bloquear_anular_con_alerta_activa; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_rf21_bloquear_anular_con_alerta_activa BEFORE UPDATE OF estado ON mycar.mantenimiento FOR EACH ROW EXECUTE FUNCTION mycar.tr_rf21_bloquear_anular_con_alerta_activa();


--
-- Name: usuario tg_usuario_edad; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_usuario_edad BEFORE INSERT OR UPDATE OF fecha_nacimiento ON mycar.usuario FOR EACH ROW EXECUTE FUNCTION mycar.tr_usuario_edad();


--
-- Name: vehiculo tg_vehiculo_validacion; Type: TRIGGER; Schema: mycar; Owner: -
--

CREATE TRIGGER tg_vehiculo_validacion BEFORE INSERT OR UPDATE ON mycar.vehiculo FOR EACH ROW EXECUTE FUNCTION mycar.tr_validar_vehiculo();


--
-- Name: alerta alerta_id_tipo_mantenimiento_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.alerta
    ADD CONSTRAINT alerta_id_tipo_mantenimiento_fkey FOREIGN KEY (id_tipo_mantenimiento) REFERENCES mycar.tipo_mantenimiento(id_tipo_mantenimiento);


--
-- Name: alerta alerta_id_vehiculo_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.alerta
    ADD CONSTRAINT alerta_id_vehiculo_fkey FOREIGN KEY (id_vehiculo) REFERENCES mycar.vehiculo(id_vehiculo) ON DELETE RESTRICT;


--
-- Name: codigo_recuperacion codigo_recuperacion_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.codigo_recuperacion
    ADD CONSTRAINT codigo_recuperacion_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE CASCADE;


--
-- Name: config_recordatorio_km config_recordatorio_km_id_vehiculo_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.config_recordatorio_km
    ADD CONSTRAINT config_recordatorio_km_id_vehiculo_fkey FOREIGN KEY (id_vehiculo) REFERENCES mycar.vehiculo(id_vehiculo) ON DELETE RESTRICT;


--
-- Name: config_recordatorio_km_usuario config_recordatorio_km_usuario_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.config_recordatorio_km_usuario
    ADD CONSTRAINT config_recordatorio_km_usuario_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: correccion_lectura_kilometraje correccion_lectura_kilometraje_id_operacion_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.correccion_lectura_kilometraje
    ADD CONSTRAINT correccion_lectura_kilometraje_id_operacion_fkey FOREIGN KEY (id_operacion) REFERENCES mycar.operacion_idempotente(id_operacion) ON DELETE RESTRICT;


--
-- Name: correccion_lectura_kilometraje correccion_lectura_kilometraje_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.correccion_lectura_kilometraje
    ADD CONSTRAINT correccion_lectura_kilometraje_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: dispositivo_push dispositivo_push_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.dispositivo_push
    ADD CONSTRAINT dispositivo_push_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE CASCADE;


--
-- Name: emision_codigo emision_codigo_id_control_correo_finalidad_tipo_correo_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.emision_codigo
    ADD CONSTRAINT emision_codigo_id_control_correo_finalidad_tipo_correo_fkey FOREIGN KEY (id_control_correo, finalidad, tipo_correo) REFERENCES mycar.control_verificacion(id_control, finalidad, tipo) ON DELETE RESTRICT;


--
-- Name: emision_codigo emision_codigo_id_operacion_finalidad_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.emision_codigo
    ADD CONSTRAINT emision_codigo_id_operacion_finalidad_fkey FOREIGN KEY (id_operacion, finalidad) REFERENCES mycar.operacion_verificacion(id_operacion, finalidad) ON DELETE RESTRICT;


--
-- Name: alerta fk_alerta_lectura_mismo_vehiculo; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.alerta
    ADD CONSTRAINT fk_alerta_lectura_mismo_vehiculo FOREIGN KEY (id_lectura_vencida_evidencia, id_vehiculo) REFERENCES mycar.lectura_kilometraje(id_lectura_km, id_vehiculo) ON DELETE RESTRICT;


--
-- Name: alerta fk_alerta_mantenimiento_atencion_mismo_vehiculo; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.alerta
    ADD CONSTRAINT fk_alerta_mantenimiento_atencion_mismo_vehiculo FOREIGN KEY (id_mantenimiento_atencion, id_vehiculo) REFERENCES mycar.mantenimiento(id_mantenimiento, id_vehiculo) ON DELETE RESTRICT;


--
-- Name: alerta fk_alerta_mantenimiento_mismo_vehiculo; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.alerta
    ADD CONSTRAINT fk_alerta_mantenimiento_mismo_vehiculo FOREIGN KEY (id_mantenimiento_referencia, id_vehiculo) REFERENCES mycar.mantenimiento(id_mantenimiento, id_vehiculo) ON DELETE RESTRICT;


--
-- Name: correccion_lectura_kilometraje fk_correccion_lectura; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.correccion_lectura_kilometraje
    ADD CONSTRAINT fk_correccion_lectura FOREIGN KEY (id_lectura_km, id_vehiculo) REFERENCES mycar.lectura_kilometraje(id_lectura_km, id_vehiculo) ON DELETE RESTRICT;


--
-- Name: mantenimiento fk_mantenimiento_lectura_mismo_vehiculo; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.mantenimiento
    ADD CONSTRAINT fk_mantenimiento_lectura_mismo_vehiculo FOREIGN KEY (id_lectura_km_referencia, id_vehiculo) REFERENCES mycar.lectura_kilometraje(id_lectura_km, id_vehiculo) ON DELETE RESTRICT;


--
-- Name: historial_alerta historial_alerta_id_alerta_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.historial_alerta
    ADD CONSTRAINT historial_alerta_id_alerta_fkey FOREIGN KEY (id_alerta) REFERENCES mycar.alerta(id_alerta) ON DELETE RESTRICT;


--
-- Name: historial_alerta historial_alerta_id_lectura_evidencia_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.historial_alerta
    ADD CONSTRAINT historial_alerta_id_lectura_evidencia_fkey FOREIGN KEY (id_lectura_evidencia) REFERENCES mycar.lectura_kilometraje(id_lectura_km) ON DELETE RESTRICT;


--
-- Name: intento_login_fallido intento_login_fallido_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.intento_login_fallido
    ADD CONSTRAINT intento_login_fallido_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: intento_verificacion intento_verificacion_id_emision_id_operacion_finalidad_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.intento_verificacion
    ADD CONSTRAINT intento_verificacion_id_emision_id_operacion_finalidad_fkey FOREIGN KEY (id_emision, id_operacion, finalidad) REFERENCES mycar.emision_codigo(id_emision, id_operacion, finalidad) ON DELETE RESTRICT;


--
-- Name: intento_verificacion intento_verificacion_id_operacion_finalidad_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.intento_verificacion
    ADD CONSTRAINT intento_verificacion_id_operacion_finalidad_fkey FOREIGN KEY (id_operacion, finalidad) REFERENCES mycar.operacion_verificacion(id_operacion, finalidad) ON DELETE RESTRICT;


--
-- Name: lectura_kilometraje lectura_kilometraje_id_operacion_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.lectura_kilometraje
    ADD CONSTRAINT lectura_kilometraje_id_operacion_fkey FOREIGN KEY (id_operacion) REFERENCES mycar.operacion_idempotente(id_operacion) ON DELETE RESTRICT;


--
-- Name: lectura_kilometraje lectura_kilometraje_id_vehiculo_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.lectura_kilometraje
    ADD CONSTRAINT lectura_kilometraje_id_vehiculo_fkey FOREIGN KEY (id_vehiculo) REFERENCES mycar.vehiculo(id_vehiculo) ON DELETE RESTRICT;


--
-- Name: mantenimiento mantenimiento_id_taller_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.mantenimiento
    ADD CONSTRAINT mantenimiento_id_taller_fkey FOREIGN KEY (id_taller) REFERENCES mycar.taller(id_taller) ON DELETE RESTRICT;


--
-- Name: mantenimiento mantenimiento_id_tipo_mantenimiento_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.mantenimiento
    ADD CONSTRAINT mantenimiento_id_tipo_mantenimiento_fkey FOREIGN KEY (id_tipo_mantenimiento) REFERENCES mycar.tipo_mantenimiento(id_tipo_mantenimiento);


--
-- Name: mantenimiento mantenimiento_id_vehiculo_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.mantenimiento
    ADD CONSTRAINT mantenimiento_id_vehiculo_fkey FOREIGN KEY (id_vehiculo) REFERENCES mycar.vehiculo(id_vehiculo) ON DELETE RESTRICT;


--
-- Name: mantenimiento_repuesto mantenimiento_repuesto_id_mantenimiento_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.mantenimiento_repuesto
    ADD CONSTRAINT mantenimiento_repuesto_id_mantenimiento_fkey FOREIGN KEY (id_mantenimiento) REFERENCES mycar.mantenimiento(id_mantenimiento) ON DELETE RESTRICT;


--
-- Name: mantenimiento_repuesto mantenimiento_repuesto_id_repuesto_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.mantenimiento_repuesto
    ADD CONSTRAINT mantenimiento_repuesto_id_repuesto_fkey FOREIGN KEY (id_repuesto) REFERENCES mycar.repuesto(id_repuesto) ON DELETE RESTRICT;


--
-- Name: notificacion notificacion_id_alerta_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.notificacion
    ADD CONSTRAINT notificacion_id_alerta_fkey FOREIGN KEY (id_alerta) REFERENCES mycar.alerta(id_alerta) ON DELETE RESTRICT;


--
-- Name: notificacion notificacion_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.notificacion
    ADD CONSTRAINT notificacion_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: notificacion notificacion_id_vehiculo_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.notificacion
    ADD CONSTRAINT notificacion_id_vehiculo_fkey FOREIGN KEY (id_vehiculo) REFERENCES mycar.vehiculo(id_vehiculo) ON DELETE RESTRICT;


--
-- Name: operacion_idempotente operacion_idempotente_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.operacion_idempotente
    ADD CONSTRAINT operacion_idempotente_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: operacion_verificacion operacion_verificacion_id_control_origen_finalidad_tipo_or_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.operacion_verificacion
    ADD CONSTRAINT operacion_verificacion_id_control_origen_finalidad_tipo_or_fkey FOREIGN KEY (id_control_origen, finalidad, tipo_origen) REFERENCES mycar.control_verificacion(id_control, finalidad, tipo) ON DELETE RESTRICT;


--
-- Name: operacion_verificacion operacion_verificacion_usuario_contexto_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.operacion_verificacion
    ADD CONSTRAINT operacion_verificacion_usuario_contexto_fkey FOREIGN KEY (usuario_contexto) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: operacion_verificacion operacion_verificacion_usuario_resultado_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.operacion_verificacion
    ADD CONSTRAINT operacion_verificacion_usuario_resultado_fkey FOREIGN KEY (usuario_resultado) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: outbox_push outbox_push_id_alerta_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.outbox_push
    ADD CONSTRAINT outbox_push_id_alerta_fkey FOREIGN KEY (id_alerta) REFERENCES mycar.alerta(id_alerta) ON DELETE SET NULL;


--
-- Name: outbox_push outbox_push_id_notificacion_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.outbox_push
    ADD CONSTRAINT outbox_push_id_notificacion_fkey FOREIGN KEY (id_notificacion) REFERENCES mycar.notificacion(id_notificacion) ON DELETE SET NULL;


--
-- Name: outbox_push outbox_push_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.outbox_push
    ADD CONSTRAINT outbox_push_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE CASCADE;


--
-- Name: preferencia_notificacion preferencia_notificacion_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.preferencia_notificacion
    ADD CONSTRAINT preferencia_notificacion_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: repuesto repuesto_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.repuesto
    ADD CONSTRAINT repuesto_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: sesion sesion_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.sesion
    ADD CONSTRAINT sesion_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: suscripcion suscripcion_id_plan_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.suscripcion
    ADD CONSTRAINT suscripcion_id_plan_fkey FOREIGN KEY (id_plan) REFERENCES mycar.plan(id_plan) ON DELETE RESTRICT;


--
-- Name: suscripcion suscripcion_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.suscripcion
    ADD CONSTRAINT suscripcion_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: taller taller_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.taller
    ADD CONSTRAINT taller_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: vehiculo vehiculo_id_combustible_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.vehiculo
    ADD CONSTRAINT vehiculo_id_combustible_fkey FOREIGN KEY (id_combustible) REFERENCES mycar.combustible(id_combustible);


--
-- Name: vehiculo vehiculo_id_tipo_aceite_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.vehiculo
    ADD CONSTRAINT vehiculo_id_tipo_aceite_fkey FOREIGN KEY (id_tipo_aceite) REFERENCES mycar.tipo_aceite(id_tipo_aceite);


--
-- Name: vehiculo vehiculo_id_tipo_motor_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.vehiculo
    ADD CONSTRAINT vehiculo_id_tipo_motor_fkey FOREIGN KEY (id_tipo_motor) REFERENCES mycar.tipo_motor(id_tipo_motor);


--
-- Name: vehiculo vehiculo_id_usuario_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.vehiculo
    ADD CONSTRAINT vehiculo_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES mycar.usuario(id_usuario) ON DELETE RESTRICT;


--
-- Name: vehiculo vehiculo_uso_vehiculo_codigo_fkey; Type: FK CONSTRAINT; Schema: mycar; Owner: -
--

ALTER TABLE ONLY mycar.vehiculo
    ADD CONSTRAINT vehiculo_uso_vehiculo_codigo_fkey FOREIGN KEY (uso_vehiculo_codigo) REFERENCES mycar.uso_vehiculo(codigo);


--
-- PostgreSQL database dump complete
--

\unrestrict cOQbLng87GW8b5yRNo6pPA8DtgMPZ15Zm0bqdgB1ZDb1mvt088bfzIOOj6FnmPn

