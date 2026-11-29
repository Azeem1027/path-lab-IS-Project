--
-- PostgreSQL database cluster dump
--

-- Started on 2026-11-15 18:21:45

\restrict RUGm5QGdfwlpGAgdY1nw0KyF9AeIIW5NwXsyB8cr7X3CD45gJMx4aCcLIbIDRzI

SET default_transaction_read_only = off;

SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;

--
-- Roles
--

CREATE ROLE postgres;
ALTER ROLE postgres WITH SUPERUSER INHERIT CREATEROLE CREATEDB LOGIN REPLICATION BYPASSRLS PASSWORD 'SCRAM-SHA-256$4096:2aSjcWRRU4OJrKdbKj8/Ww==$CKawaKmX5Cr0SoYBHsFsJgyvbpk6b+JC663yRAaZo6Q=:bJHYb4fdSpu9CqLE00S7cuAEE6rZv1uUg1mGtF9XXxU=';

--
-- User Configurations
--








\unrestrict RUGm5QGdfwlpGAgdY1nw0KyF9AeIIW5NwXsyB8cr7X3CD45gJMx4aCcLIbIDRzI

--
-- Databases
--

--
-- Database "template1" dump
--

\connect template1

--
-- PostgreSQL database dump
--

\restrict 3hdf9cGFQZO8yUsvyHOnidtjgVcuPhoGSYjCh7e9XtCEWxfW8SFwUZLs53EaSrQ

-- Dumped from database version 18.7
-- Dumped by pg_dump version 18.7

-- Started on 2026-11-15 18:21:45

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

-- Completed on 2026-11-15 18:21:46

--
-- PostgreSQL database dump complete
--

\unrestrict 3hdf9cGFQZO8yUsvyHOnidtjgVcuPhoGSYjCh7e9XtCEWxfW8SFwUZLs53EaSrQ

--
-- Database "pathology_db" dump
--

--
-- PostgreSQL database dump
--

\restrict AuaFX5xbfI0fOaSO9Qj684L7NvdeEbvdrmC6LbefOjpjgDq0IeC7n6zWfHncGMS

-- Dumped from database version 18.7
-- Dumped by pg_dump version 18.7

-- Started on 2026-11-15 18:21:46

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
-- TOC entry 5076 (class 1262 OID 16389)
-- Name: pathology_db; Type: DATABASE; Schema: -; Owner: postgres
--

CREATE DATABASE pathology_db WITH TEMPLATE = template0 ENCODING = 'UTF8' LOCALE_PROVIDER = libc LOCALE = 'English_Pakistan.1252';


ALTER DATABASE pathology_db OWNER TO postgres;

\unrestrict AuaFX5xbfI0fOaSO9Qj684L7NvdeEbvdrmC6LbefOjpjgDq0IeC7n6zWfHncGMS
\connect pathology_db
\restrict AuaFX5xbfI0fOaSO9Qj684L7NvdeEbvdrmC6LbefOjpjgDq0IeC7n6zWfHncGMS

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
-- TOC entry 5 (class 2615 OID 16522)
-- Name: public; Type: SCHEMA; Schema: -; Owner: postgres
--

-- *not* creating schema, since initdb creates it


ALTER SCHEMA public OWNER TO postgres;

--
-- TOC entry 5077 (class 0 OID 0)
-- Dependencies: 5
-- Name: SCHEMA public; Type: COMMENT; Schema: -; Owner: postgres
--

COMMENT ON SCHEMA public IS '';


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- TOC entry 220 (class 1259 OID 16524)
-- Name: admins; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.admins (
    id integer NOT NULL,
    username character varying NOT NULL,
    password character varying NOT NULL
);


ALTER TABLE public.admins OWNER TO postgres;

--
-- TOC entry 219 (class 1259 OID 16523)
-- Name: admins_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.admins_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.admins_id_seq OWNER TO postgres;

--
-- TOC entry 5079 (class 0 OID 0)
-- Dependencies: 219
-- Name: admins_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.admins_id_seq OWNED BY public.admins.id;


--
-- TOC entry 228 (class 1259 OID 16584)
-- Name: appointments; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.appointments (
    id integer NOT NULL,
    patient_id integer NOT NULL,
    test_name character varying NOT NULL,
    appointment_date character varying NOT NULL,
    appointment_time character varying NOT NULL,
    sample_status character varying NOT NULL,
    created_at timestamp without time zone
);


ALTER TABLE public.appointments OWNER TO postgres;

--
-- TOC entry 227 (class 1259 OID 16583)
-- Name: appointments_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.appointments_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.appointments_id_seq OWNER TO postgres;

--
-- TOC entry 5080 (class 0 OID 0)
-- Dependencies: 227
-- Name: appointments_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.appointments_id_seq OWNED BY public.appointments.id;


--
-- TOC entry 222 (class 1259 OID 16538)
-- Name: doctors; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.doctors (
    id integer NOT NULL,
    username character varying NOT NULL,
    password character varying NOT NULL,
    name character varying NOT NULL,
    specialization character varying
);


ALTER TABLE public.doctors OWNER TO postgres;

--
-- TOC entry 221 (class 1259 OID 16537)
-- Name: doctors_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.doctors_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.doctors_id_seq OWNER TO postgres;

--
-- TOC entry 5081 (class 0 OID 0)
-- Dependencies: 221
-- Name: doctors_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.doctors_id_seq OWNED BY public.doctors.id;


--
-- TOC entry 226 (class 1259 OID 16568)
-- Name: patients; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.patients (
    id integer NOT NULL,
    username character varying,
    password character varying,
    name character varying NOT NULL,
    cnic text NOT NULL,
    cnic_hash character varying,
    contact text NOT NULL,
    medical_history text,
    created_at timestamp without time zone
);


ALTER TABLE public.patients OWNER TO postgres;

--
-- TOC entry 225 (class 1259 OID 16567)
-- Name: patients_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.patients_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.patients_id_seq OWNER TO postgres;

--
-- TOC entry 5082 (class 0 OID 0)
-- Dependencies: 225
-- Name: patients_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.patients_id_seq OWNED BY public.patients.id;


--
-- TOC entry 224 (class 1259 OID 16553)
-- Name: technicians; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.technicians (
    id integer NOT NULL,
    username character varying NOT NULL,
    password character varying NOT NULL,
    name character varying NOT NULL,
    department character varying
);


ALTER TABLE public.technicians OWNER TO postgres;

--
-- TOC entry 223 (class 1259 OID 16552)
-- Name: technicians_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.technicians_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.technicians_id_seq OWNER TO postgres;

--
-- TOC entry 5083 (class 0 OID 0)
-- Dependencies: 223
-- Name: technicians_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.technicians_id_seq OWNED BY public.technicians.id;


--
-- TOC entry 230 (class 1259 OID 16605)
-- Name: test_results; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.test_results (
    id integer NOT NULL,
    appointment_id integer NOT NULL,
    result_value text NOT NULL,
    unit character varying,
    reference_range character varying,
    remarks text,
    recorded_at timestamp without time zone
);


ALTER TABLE public.test_results OWNER TO postgres;

--
-- TOC entry 229 (class 1259 OID 16604)
-- Name: test_results_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.test_results_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.test_results_id_seq OWNER TO postgres;

--
-- TOC entry 5084 (class 0 OID 0)
-- Dependencies: 229
-- Name: test_results_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.test_results_id_seq OWNED BY public.test_results.id;


--
-- TOC entry 4881 (class 2604 OID 16527)
-- Name: admins id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.admins ALTER COLUMN id SET DEFAULT nextval('public.admins_id_seq'::regclass);


--
-- TOC entry 4885 (class 2604 OID 16587)
-- Name: appointments id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.appointments ALTER COLUMN id SET DEFAULT nextval('public.appointments_id_seq'::regclass);


--
-- TOC entry 4882 (class 2604 OID 16541)
-- Name: doctors id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.doctors ALTER COLUMN id SET DEFAULT nextval('public.doctors_id_seq'::regclass);


--
-- TOC entry 4884 (class 2604 OID 16571)
-- Name: patients id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.patients ALTER COLUMN id SET DEFAULT nextval('public.patients_id_seq'::regclass);


--
-- TOC entry 4883 (class 2604 OID 16556)
-- Name: technicians id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.technicians ALTER COLUMN id SET DEFAULT nextval('public.technicians_id_seq'::regclass);


--
-- TOC entry 4886 (class 2604 OID 16608)
-- Name: test_results id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.test_results ALTER COLUMN id SET DEFAULT nextval('public.test_results_id_seq'::regclass);


--
-- TOC entry 5060 (class 0 OID 16524)
-- Dependencies: 220
-- Data for Name: admins; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.admins (id, username, password) FROM stdin;
1	admin	$argon2id$v=19$m=65536,t=3,p=4$mHPGrn2VKzbZEzguwYnuDA$IVRiYinmetJF+RoPJeC9HIKXtbCI/6EYjO4nmMvjo64
\.


--
-- TOC entry 5068 (class 0 OID 16584)
-- Dependencies: 228
-- Data for Name: appointments; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.appointments (id, patient_id, test_name, appointment_date, appointment_time, sample_status, created_at) FROM stdin;
1	1	Complete Blood Count (CBC)	2026-11-20	10:00 AM	Completed	2026-11-15 05:38:20.478697
2	1	Complete Blood Count (CBC)	2026-11-15	08:00 AM - 09:00 AM	Scheduled	2026-11-15 11:57:53.766741
\.


--
-- TOC entry 5062 (class 0 OID 16538)
-- Dependencies: 222
-- Data for Name: doctors; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.doctors (id, username, password, name, specialization) FROM stdin;
1	dr_smith	$argon2id$v=19$m=65536,t=3,p=4$gJPQsvKUoesvXNkw5ogiRA$Ld+2sgtY7w4fficfLaP2Nm08bTbsaAklTrXfuDyFW10	Dr. Sarah Smith	Hematopathology & Clinical Diagnostics
\.


--
-- TOC entry 5066 (class 0 OID 16568)
-- Dependencies: 226
-- Data for Name: patients; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.patients (id, username, password, name, cnic, cnic_hash, contact, medical_history, created_at) FROM stdin;
1	john_doe	$argon2id$v=19$m=65536,t=3,p=4$CWzumm9S58dQk7IOGCuSTg$wcEXh9FMB8D63mx90xB/nE4enn5kHyoCcnBKKmusVMI	John Doe	{"v": 1, "wrapped_dek": "fHE+tMvRgXimwpO2TGFTqgCSJXxhQh+JrMqNroRP2yY0aBwRKQuuLj7CvdTidHIm", "dek_nonce": "FoLH51wmz63jiH4C", "data_nonce": "tv/jQSWGoGrgw/4u", "ciphertext": "uINrBbM780HJHhrrREKgJ6P8EcY+/748xmGb2BZgQw=="}	6e52094b264ac4176921260a65e2851ff7aa951aa78fb14a4d7d5fcf5e8cf9d4	{"v": 1, "wrapped_dek": "Wivm06tlcueg7w5oQv+C342MM2466K+wzKBcyRUGK5WKBiQdgV0B87AqtXUUlVBl", "dek_nonce": "hCeRFqzUbuId8jNi", "data_nonce": "IxbcACyTvbSf9RFu", "ciphertext": "NsLTzCc5EHreugzkbaXffsUi3TY+fGWdGH4pWUMOhw=="}	{"v": 1, "wrapped_dek": "eCfKnT0RAoMbtL0pDfr2nES98csTr3tlpi9Dw2VwzPN/MvYBuo9Y7gnQUnbrPNVq", "dek_nonce": "HoH8uy7Xr/MDkMrW", "data_nonce": "6lT6cj7suuRlHoV1", "ciphertext": "Pc5JcUeuVNZ6gv2kt+iu59KpS3mF3+15hHXdwjRLq8l3zhK05UwinrQZjQxGR9djTd5tyszBL8WgJZo3jDsDoHQYDHxmvP+TpS+B2i0rWGNwFv8t/4jjmg=="}	2026-11-15 05:38:20.47152
\.


--
-- TOC entry 5064 (class 0 OID 16553)
-- Dependencies: 224
-- Data for Name: technicians; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.technicians (id, username, password, name, department) FROM stdin;
1	tech_alex	$argon2id$v=19$m=65536,t=3,p=4$PnunxRaXmxa/JlR8xAvt0g$xTZUN0+TwXeJRcnrtf8/Xa1halyUu9ZAAkbfg9t8sqo	Alex Morgan	Hematology & Diagnostic Testing
\.


--
-- TOC entry 5070 (class 0 OID 16605)
-- Dependencies: 230
-- Data for Name: test_results; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.test_results (id, appointment_id, result_value, unit, reference_range, remarks, recorded_at) FROM stdin;
1	1	{"v": 1, "wrapped_dek": "LgnH6T8l9odMFqZCB1vnrz4dLNyPByQstFMoxBY8u1iJQT7Kok3gY+Ea1d3ynat4", "dek_nonce": "pi0MomjOkGRLGJuV", "data_nonce": "rpvkCCajofwrMurF", "ciphertext": "l2vACb2S5AgpTf/H/KPfrV+CK54="}	g/dL	13.5 - 17.5 g/dL	{"v": 1, "wrapped_dek": "Soy/0ymbxvahMwmn12o6+XIc+hGfZrxRtZ6WshQ7duWrKCv3SDoXEmmN76ZQKMv8", "dek_nonce": "KT3wGfkae8gpgvpF", "data_nonce": "vo0isZI9GZC0aBA7", "ciphertext": "dtG8Y1Lctm21qi/ePNBQ++DjOCbDoFY5KtVTfDvTD1vBDrCqMUGXyKkFEKvLcYbKGBGYN+CU0zhI8+aVuAC8"}	2026-11-15 05:38:20.486265
\.


--
-- TOC entry 5085 (class 0 OID 0)
-- Dependencies: 219
-- Name: admins_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.admins_id_seq', 1, true);


--
-- TOC entry 5086 (class 0 OID 0)
-- Dependencies: 227
-- Name: appointments_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.appointments_id_seq', 2, true);


--
-- TOC entry 5087 (class 0 OID 0)
-- Dependencies: 221
-- Name: doctors_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.doctors_id_seq', 1, true);


--
-- TOC entry 5088 (class 0 OID 0)
-- Dependencies: 225
-- Name: patients_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.patients_id_seq', 1, true);


--
-- TOC entry 5089 (class 0 OID 0)
-- Dependencies: 223
-- Name: technicians_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.technicians_id_seq', 1, true);


--
-- TOC entry 5090 (class 0 OID 0)
-- Dependencies: 229
-- Name: test_results_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.test_results_id_seq', 1, true);


--
-- TOC entry 4888 (class 2606 OID 16534)
-- Name: admins admins_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.admins
    ADD CONSTRAINT admins_pkey PRIMARY KEY (id);


--
-- TOC entry 4905 (class 2606 OID 16597)
-- Name: appointments appointments_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.appointments
    ADD CONSTRAINT appointments_pkey PRIMARY KEY (id);


--
-- TOC entry 4892 (class 2606 OID 16549)
-- Name: doctors doctors_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.doctors
    ADD CONSTRAINT doctors_pkey PRIMARY KEY (id);


--
-- TOC entry 4903 (class 2606 OID 16579)
-- Name: patients patients_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.patients
    ADD CONSTRAINT patients_pkey PRIMARY KEY (id);


--
-- TOC entry 4898 (class 2606 OID 16564)
-- Name: technicians technicians_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.technicians
    ADD CONSTRAINT technicians_pkey PRIMARY KEY (id);


--
-- TOC entry 4909 (class 2606 OID 16615)
-- Name: test_results test_results_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.test_results
    ADD CONSTRAINT test_results_pkey PRIMARY KEY (id);


--
-- TOC entry 4889 (class 1259 OID 16535)
-- Name: ix_admins_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_admins_id ON public.admins USING btree (id);


--
-- TOC entry 4890 (class 1259 OID 16536)
-- Name: ix_admins_username; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_admins_username ON public.admins USING btree (username);


--
-- TOC entry 4906 (class 1259 OID 16603)
-- Name: ix_appointments_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_appointments_id ON public.appointments USING btree (id);


--
-- TOC entry 4893 (class 1259 OID 16550)
-- Name: ix_doctors_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_doctors_id ON public.doctors USING btree (id);


--
-- TOC entry 4894 (class 1259 OID 16551)
-- Name: ix_doctors_username; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_doctors_username ON public.doctors USING btree (username);


--
-- TOC entry 4899 (class 1259 OID 16582)
-- Name: ix_patients_cnic_hash; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_patients_cnic_hash ON public.patients USING btree (cnic_hash);


--
-- TOC entry 4900 (class 1259 OID 16580)
-- Name: ix_patients_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_patients_id ON public.patients USING btree (id);


--
-- TOC entry 4901 (class 1259 OID 16581)
-- Name: ix_patients_username; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_patients_username ON public.patients USING btree (username);


--
-- TOC entry 4895 (class 1259 OID 16565)
-- Name: ix_technicians_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_technicians_id ON public.technicians USING btree (id);


--
-- TOC entry 4896 (class 1259 OID 16566)
-- Name: ix_technicians_username; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_technicians_username ON public.technicians USING btree (username);


--
-- TOC entry 4907 (class 1259 OID 16621)
-- Name: ix_test_results_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_test_results_id ON public.test_results USING btree (id);


--
-- TOC entry 4910 (class 2606 OID 16598)
-- Name: appointments appointments_patient_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.appointments
    ADD CONSTRAINT appointments_patient_id_fkey FOREIGN KEY (patient_id) REFERENCES public.patients(id);


--
-- TOC entry 4911 (class 2606 OID 16616)
-- Name: test_results test_results_appointment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.test_results
    ADD CONSTRAINT test_results_appointment_id_fkey FOREIGN KEY (appointment_id) REFERENCES public.appointments(id);


--
-- TOC entry 5078 (class 0 OID 0)
-- Dependencies: 5
-- Name: SCHEMA public; Type: ACL; Schema: -; Owner: postgres
--

REVOKE USAGE ON SCHEMA public FROM PUBLIC;
GRANT ALL ON SCHEMA public TO PUBLIC;


-- Completed on 2026-11-15 18:21:46

--
-- PostgreSQL database dump complete
--

\unrestrict AuaFX5xbfI0fOaSO9Qj684L7NvdeEbvdrmC6LbefOjpjgDq0IeC7n6zWfHncGMS

--
-- Database "postgres" dump
--

\connect postgres

--
-- PostgreSQL database dump
--

\restrict fMZFuLxn2XEdjFAyUh5Eph2lFtZpJaoFI3UQ9nudo6IJVC9gUJ2750IoNegV15L

-- Dumped from database version 18.7
-- Dumped by pg_dump version 18.7

-- Started on 2026-11-15 18:21:46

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

-- Completed on 2026-11-15 18:21:46

--
-- PostgreSQL database dump complete
--

\unrestrict fMZFuLxn2XEdjFAyUh5Eph2lFtZpJaoFI3UQ9nudo6IJVC9gUJ2750IoNegV15L

-- Completed on 2026-11-15 18:21:46

--
-- PostgreSQL database cluster dump complete
--

