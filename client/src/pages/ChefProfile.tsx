import { useParams, Link } from "react-router-dom";
import { useCulinaryData } from "@/hooks/use-data";
import { ArrowLeft, ChefHat } from "lucide-react";
import { RestaurantCard } from "@/components/RestaurantCard";

export default function ChefProfile() {
  const { id } = useParams<{ id: string }>();
  const { chefs, restaurants } = useCulinaryData();

  const chef = chefs.find(c => c.id === id);
  const chefRestaurants = restaurants.filter(r => r.appearances.some(a => a.chefId === chef?.id));

  // Unsplash fallback
  const heroImage = "https://images.unsplash.com/photo-1577219491135-ce391730fb2c?q=80&w=1977&auto=format&fit=crop";

  if (!chef) return <div className="h-screen flex items-center justify-center">Chef not found</div>;

  const isBlackTeam = chef.team === "BLACK";

  return (
    <div className={`min-h-screen ${isBlackTeam ? 'bg-zinc-950 text-zinc-50' : 'bg-zinc-50 text-zinc-900'}`}>
      {/* Header */}
      <div className="p-4 flex items-center gap-4 sticky top-0 bg-inherit/80 backdrop-blur-sm z-20">
        <Link to="/explore">
          <button className={`p-2 rounded-full hover:bg-white/10 ${isBlackTeam ? 'text-white' : 'text-black'}`}>
            <ArrowLeft className="w-6 h-6" />
          </button>
        </Link>
        <h1 className="font-display font-bold text-lg">Chef Profile</h1>
      </div>

      <div className="px-6 py-4 flex flex-col items-center text-center">
        <h2 className="text-4xl font-display font-black mb-2 tracking-tight">{chef.nameKo}</h2>
        
        <div className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-bold tracking-widest uppercase mb-4 ${
          isBlackTeam ? 'bg-white text-black' : 'bg-black text-white'
        }`}>
          {chef.team} SPOON
        </div>

        {/* 순위 정보 */}
        {chef.meta?.ranking && (
          <div className={`mb-4 px-4 py-3 rounded-lg border ${
            isBlackTeam ? 'bg-zinc-900 border-zinc-800' : 'bg-white border-zinc-200'
          }`}>
            <div className="flex items-center justify-center gap-2 text-sm">
              {chef.meta.ranking.stageCode === 'WINNER' && (
                <span className="text-2xl">🏆</span>
              )}
              {chef.meta.ranking.stageCode === 'RUNNER_UP' && (
                <span className="text-2xl">🥈</span>
              )}
              <span className="font-bold">{chef.meta.ranking.labelKo}</span>
            </div>
            {chef.meta.ranking.rankMin && (
              <div className="text-center text-xs mt-1 opacity-70">
                최종 {chef.meta.ranking.rankMin}위
              </div>
            )}
          </div>
        )}

        {chef.description && (
          <p className={`text-sm mb-6 ${
            isBlackTeam ? 'text-zinc-400' : 'text-zinc-600'
          }`}>
            {chef.description}
          </p>
        )}

        <div className="flex flex-wrap justify-center gap-2 mb-8">
          {chef.tags?.map(tag => (
            <span key={tag} className={`text-xs px-2 py-1 rounded border ${
              isBlackTeam ? 'border-zinc-800 bg-zinc-900' : 'border-zinc-200 bg-white'
            }`}>
              {tag}
            </span>
          ))}
        </div>

        <div className="w-full max-w-md space-y-6 text-left">
          <h3 className="font-bold text-lg flex items-center gap-2">
            <ChefHat className="w-5 h-5 text-primary" />
            Restaurants
          </h3>
          <div className="grid gap-4">
             {chefRestaurants.map(r => (
               <RestaurantCard key={r.id} restaurant={r} variant="compact" />
             ))}
             {chefRestaurants.length === 0 && (
               <p className="text-sm opacity-50 italic">No restaurants linked currently.</p>
             )}
          </div>
        </div>
      </div>
    </div>
  );
}
