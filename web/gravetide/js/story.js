// The campaign's words. Speakers are portrait names; `null` is the narrator.

export const NAMES = { ysolde: 'Ysolde', corin: 'Corin', maud: 'Maud', tam: 'Old Tam', drusk: 'Drusk', varr: 'Varr the Hierophant', deep: 'The Sleeper' };
export const THEIRS = ['drusk', 'varr', 'deep'];

export const MISSIONS = [
  {
    name: 'The Drowned Road',
    place: 'Southmarch',
    goal: 'Put down every one of them',
    before: [
      [null, 'The winter the star went black, the sea began giving back its dead. They came up the beaches in their thousands, and there were living men walking with them, singing.'],
      [null, 'Of nine kingdoms, Auren still keeps its lamps lit. It has one marshal left.'],
      ['ysolde', 'That\'s the king\'s road. Those are the king\'s soldiers standing on it. We buried them in autumn.'],
      ['drusk', 'And up they got! Wonderful, isn\'t it? Nobody stays down any more. Come into the water, marshal. It\'s warm once you stop breathing.'],
      ['ysolde', 'Spears to the front. That rider was a horseman once, and a dead horse still won\'t charge a wall of points.'],
      [null, 'Tap one of your units, then a blue tile to move, or a red enemy to attack. The forecast shows exactly what will happen before you commit.'],
    ],
    after: [
      ['drusk', 'Ha! Cut me again, I hardly noticed. I sold that part already.'],
      ['ysolde', 'Sold it to whom?'],
      ['drusk', 'Go and stand on the shore some night. He\'ll tell you himself. He knows all your names.'],
    ],
  },
  {
    name: 'Last Bread',
    place: 'Millbrook',
    goal: 'Tear down their fane',
    before: [
      ['tam', 'You\'re the marshal? Thank the lamps. They\'ve put up an idol across the water, and the wheat has started leaning toward it.'],
      ['ysolde', 'Is it still wheat?'],
      ['tam', 'For now. My villager will build whatever you ask. A mill in the wheat, farms right around it, a mine on the gold across the way, and the rest beside the town. The town centre can train you more hands.'],
      ['corin', 'Corin of Ashby, my lady. I have a horse, a lance, and no home to go back to.'],
      ['ysolde', 'Keep him away from spears, Corin. The horse, I mean. You I hardly know.'],
    ],
    after: [
      ['tam', 'Bread. Eat it slowly. There are children here who have never seen a whole loaf.'],
      ['corin', 'I looked under the idol. They\'d been feeding it. Grain first, and then when the grain ran out...'],
      ['ysolde', 'Burn what\'s left. Who taught them to build it?'],
      ['corin', 'There was a seal in the stone. A hawk. That\'s Varr\'s, the king\'s own confessor.'],
    ],
  },
  {
    name: 'Ten Nights at the Ford',
    place: 'Auren Ford',
    goal: 'Hold out for 10 turns',
    before: [
      ['maud', 'Stop there. One more step and you\'re standing on my brother. I\'d rather you didn\'t wake him.'],
      ['ysolde', 'Who are you?'],
      ['maud', 'Maud. I keep the wood, what\'s left of it. The moon is coming full, and everything drowned between here and the sea is walking to this ford. More than you can kill.'],
      ['corin', 'Can we not simply leave?'],
      ['tam', 'And go where? Every soul from Millbrook is asleep behind that town centre.'],
      ['maud', 'They only walk while the moon is up. There are three bridges. Ten turns, and it sets.'],
      ['ysolde', 'Then we hold. Spears on the bridges, archers behind them.'],
    ],
    after: [
      [null, 'On the eleventh morning the moon went down behind the Downs, and the dead lay down in the river where they stood.'],
      ['maud', 'You held. I had a bet with myself that you wouldn\'t.'],
      ['ysolde', 'Come with us, Maud. You can go on betting against us from closer by.'],
    ],
  },
  {
    name: 'The Bone Downs',
    place: 'The Downs',
    goal: 'Tear down their fane',
    before: [
      ['corin', 'I learned to ride here. Those pens were my father\'s stables.'],
      ['maud', 'What\'s that on the horizon? Behind the hills. That wasn\'t there yesterday.'],
      ['ysolde', 'Don\'t look at it.'],
      ['maud', 'It\'s looking at me.'],
      ['corin', 'They\'ll send every rider they have. They\'ll go around your line and straight for the archers.'],
      ['maud', 'Charming. I\'d like a lot of spearmen, please.'],
    ],
    after: [
      ['corin', 'I found my father\'s horse. It knew me. I had to... It knew me, my lady.'],
      ['ysolde', 'I\'m sorry, Corin.'],
      ['corin', 'One road left, and one castle on it. Sarn. Nobody has ever taken Sarn.'],
    ],
  },
  {
    name: 'The Black Sarn',
    place: 'Sarn Gap',
    goal: 'Tear down their fane and the black spire',
    before: [
      ['drusk', 'Marshal! Do you like it? We didn\'t build it. We sang, and it grew.'],
      ['ysolde', 'Swords won\'t scratch that. We need rams, and only a castle can build a ram.'],
      ['tam', 'So raise a castle! Any villager with a good patch of ground can do it. Just not up against the town.'],
      ['maud', 'And stay two tiles back until the rams are up. The spire has eyes, and the eyes shoot.'],
    ],
    after: [
      ['drusk', 'It\'s gone quiet. In my head. Gods, how long was I... Listen. Listen, before he comes back.'],
      ['drusk', 'Varr is at Hawkhold with the king\'s crown on an altar. One more night of singing and the Sleeper stands up. All the way up.'],
      ['ysolde', 'And if Varr stops singing?'],
      ['drusk', 'Then nobody alive remembers the words.'],
    ],
  },
  {
    name: 'Gravetide',
    place: 'Hawkhold',
    goal: 'Slay Varr the Hierophant',
    before: [
      ['varr', 'You are tired, marshal. You have buried everyone you ever led. I offer them back to you, every one, and no grave ever again.'],
      ['ysolde', 'I\'ve met them. They weren\'t back.'],
      ['deep', 'YSOLDE.'],
      ['tam', 'Don\'t answer it, girl.'],
      ['corin', 'Varr rides in full plate. That means spears, my lady. Many, many spears.'],
      ['ysolde', 'Light every lamp we have. I want him to see us coming.'],
    ],
    after: [
      ['varr', 'The last verse... someone must sing the last...'],
      ['ysolde', 'No. Let it be quiet.'],
      ['deep', 'I HAVE SLEPT BEFORE.'],
      [null, 'It took until dawn to sink. The wave it left behind came as far as the gates of Hawkhold, and stopped there, and went out.'],
      ['tam', 'Will it stay down?'],
      ['ysolde', 'Long enough to plant wheat.'],
      [null, 'In spring a star came back. It was small, and a little to the left of where it used to be. Nobody minded. Here ends the Gravetide. Thank you for playing.'],
    ],
  },
];

/** Name, plural, and what it does. */
export const LEARN = {
  units: {
    1: ['Villager', 'villagers', 'The only one who can build. Also repairs a building by standing in it'],
    2: ['Spearman', 'spearmen', 'Double damage to anything on a horse'],
    3: ['Swordsman', 'swordsmen', 'Cuts down spears'],
    4: ['Archer', 'archers', 'Shoots two tiles, three from a hill, and cannot fight up close'],
    5: ['Horseman', 'horsemen', 'Fast. Rides down everyone on foot except spears'],
    6: ['Knight', 'knights', 'An armoured horseman. Still fears spears'],
    7: ['Ram', 'rams', 'Slow, and breaks walls like nothing else'],
  },
  /** Theirs fight by the same rules as the unit each one used to be. */
  horde: {
    1: ['Thrall', 'thralls', 'Raises everything the cult builds. Barely fights, so kill it first'],
    2: ['Drowned spear', 'drowned spears', 'Fights as a spearman. Double damage to anything on a horse'],
    3: ['Zealot', 'zealots', 'Fights as a swordsman. Cuts down spears'],
    4: ['Bone archer', 'bone archers', 'Shoots two tiles, three from a hill. Helpless up close'],
    5: ['Hollow rider', 'hollow riders', 'Fights as a horseman. Fast, and fears only spears'],
    6: ['Abyssal knight', 'abyssal knights', 'Fights as a knight. Heavy armour, and still fears spears'],
    7: ['Shoggoth', 'shoggoths', 'Fights as a ram. Slow, and eats walls'],
  },
  works: {
    1: ['Town centre', 'Trains villagers, who build the town out from it'],
    2: ['House', 'Room for 4 more units'],
    3: ['Barracks', 'Trains spearmen and swordsmen'],
    4: ['Archery range', 'Trains archers'],
    5: ['Stable', 'Trains horsemen'],
    6: ['Smithy', 'All your units hit for 2 more'],
    7: ['Mill', '15 food a turn. Farms attach to it'],
    8: ['Farm', '10 food a turn'],
    9: ['Mine', '25 gold a turn'],
    10: ['Castle', 'Trains every fighter, knights and rams included. Shoots two tiles'],
    11: ['Market', 'Swaps food and gold at a loss. Each turn a different mercenary offers to join, for half as much again as training one'],
  },
  blight: {
    1: ['Fane', 'An idol of the Sleeper. Thralls come out of it, and their town grows around it'],
    2: ['Bone hut', 'Room for 4 more of them'],
    3: ['Drowning pool', 'Raises drowned spears and zealots'],
    4: ['Ossuary', 'Raises bone archers'],
    5: ['Carrion pens', 'Raises hollow riders'],
    6: ['Black forge', 'All of them hit for 2 more'],
    7: ['Bone mill', '15 food a turn for them'],
    8: ['Fungus bed', '10 food a turn for them'],
    9: ['Deep shaft', '25 gold a turn for them'],
    10: ['Black spire', 'Raises abyssal knights and shoggoths. Shoots two tiles. Bring rams'],
  },
  ground: { '.': 'Moor', '=': 'Road', f: 'Dead wood', h: 'Hill', '^': 'Mountain', '~': 'Black water', b: 'Bridge', w: 'Wheat field', g: 'Gold seam' },
  notes: {
    '=': 'Half the effort to cross', b: 'Half the effort to cross', f: '1 cover. Slow, above all for horses', h: '2 cover. Archers shoot further',
    '^': 'Nobody crosses', '~': 'Nobody who goes in comes out the same. Cross at a bridge', w: 'A villager can raise a mill here', g: 'A villager can dig a mine here', '.': 'Open ground',
  },
};
