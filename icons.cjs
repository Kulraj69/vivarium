const L=require("lucide"), fs=require("fs");
const icons={};
for(const name of 'Globe UsersRound ChartNoAxesCombined BrainCircuit ChevronDown Settings2 Settings Volume2 VolumeX Plus Minus Maximize Minimize Scan Map MapPin Layers Pause Play SkipForward Ellipsis SlidersHorizontal ListFilter History ChevronRight Activity Sprout Sun CloudRain CloudSun Moon Snowflake Leaf Flame Heart Brain Wheat BookOpen Trees House MessagesSquare CircleHelp X Target Pencil Check Download Upload RotateCcw Search Clock3 Zap Clock Compass Footprints CirclePlus Dna PackagePlus Cpu NotebookText Database Eye EyeOff CloudLightning Info RefreshCw CircleCheck TrendingUp CirclePause NotebookPen BookOpenText Cloud Globe2 Apple ArrowUpRight ChartSpline Lightbulb UserRoundPlus Gauge CalendarDays Timer Crosshair Sparkles Focus UserRound Wind Pickaxe Hammer Fish Flower2 HandHeart Binoculars Archive'.split(' ')){
if(!L[name]){console.log(name);continue}
icons[name]=L[name].map(([tag,attrs])=>'<'+tag+' '+Object.entries(attrs).map(([k,v])=>k+'="'+v+'"').join(' ')+'/>').join('')}
fs.writeFileSync('dist/icons.js','const icons='+JSON.stringify(icons))
