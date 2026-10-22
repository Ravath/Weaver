PRAGMA foreign_keys = ON;

INSERT INTO Languages (id, name) VALUES
	(1, 'English'),
	(2, 'French'),
	(3, 'Japanese');

INSERT INTO Rpgs (id, tag, name, major, minor) VALUES
	(1, 'DD5E', 'Dungeons & Dragons 5e', 5, 0),
	(2, 'PF2E', 'Pathfinder 2e', 2, 0),
	(3, 'DD35', 'Dungeons & Dragons 3.5', 3, 5);

INSERT INTO Books (id, rpg_id, tag, name) VALUES
	(1, 1, 'DD5E_PHB', 'Player''s Handbook'),
	(2, 1, 'DD5E_MM', 'Monster Manual'),
	(3, 2, 'PF2E_CRB', 'Core Rulebook'),
	(4, 3, 'DD35_PHB', 'Player''s Handbook');

INSERT INTO Resources (id, book_id, tag, category, subcategory, data) VALUES
	(1, 1, 'DD5EC001', 1, 1, '{"type":"class","key":"fighter","level":1}'),
	(2, 1, 'DD5EC002', 1, 1, '{"type":"class","key":"wizard","level":1}'),
	(3, 2, 'DD5EM001', 2, 1, '{"type":"creature","key":"goblin","challenge":0.25}'),
	(4, 3, 'PF2EC001', 1, 2, '{"type":"class","key":"fighter","level":1}'),
	(5, 4, 'DD35C001', 1, 1, '{"type":"class","key":"fighter","level":1}');

INSERT INTO Resource_texts
	(id, resource_id, language_id, name, description)
VALUES
	(1, 1, 1, 'Fighter', 'A resilient martial combatant.'),
	(2, 1, 2, 'Guerrier', 'Un combattant martial resistant.'),
	(3, 2, 1, 'Wizard', 'A spellcaster who studies arcane magic.'),
	(4, 2, 2, 'Magicien', 'Un lanceur de sorts qui etudie la magie arcanique.'),
	(5, 3, 1, 'Goblin', 'A small, cunning humanoid creature.'),
	(6, 3, 2, 'Gobelin', 'Une petite creature humanoide russee.'),
	(7, 4, 1, 'Fighter', 'A trained warrior who excels at martial combat.'),
	(8, 4, 2, 'Guerrier', 'Un guerrier entraine au combat martial.');

INSERT INTO Categories (language_id, rpg_id, category, subcategory, name) VALUES
	(1, 1, 1, 0, 'Classes'),
	(1, 1, 1, 1, 'Base Classes'),
	(1, 1, 1, 2, 'Prestige Classes'),
	(1, 1, 2, 0, 'Creatures'),
	(1, 1, 3, 0, 'Feats'),
	(2, 1, 1, 0, 'Classes'),
	(2, 1, 1, 1, 'Classes de base'),
	(2, 1, 1, 2, 'Classes de prestige'),
	(2, 1, 2, 0, 'Creatures'),
	(2, 1, 3, 0, 'Dons');
