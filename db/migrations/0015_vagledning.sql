-- Vägledning för bedömningen: några punkter om hur medlemmarna ska tänka
-- när de svarar, t.ex. "svara utifrån er verksamhet, inte utifrån hur
-- systemet fungerar i dag". Visas under en röd flik i högerkanten på
-- bedömningssidan och medlemmarnas svarssida, bredvid ordlistan.
--
-- Texten är organisationens egen (den nämner gärna systemet som ersätts) och
-- redigeras av admin under Inställningar, en punkt per rad. Tomt = ingen
-- flik, så en ny organisation får aldrig en annans råd.
ALTER TABLE instans ADD COLUMN vagledning TEXT NOT NULL DEFAULT '';
