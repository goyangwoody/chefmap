import { useParams, Link } from "react-router-dom";
import { useCulinaryData } from "@/hooks/use-data";
import { ArrowLeft, MapPin, ExternalLink, Globe, Phone, Star } from "lucide-react";
import { BottomNav } from "@/components/BottomNav";
import { Button } from "@/components/ui/button";

export default function RestaurantDetail() {
  const { id } = useParams<{ id: string }>();
  const { restaurants, isLoading } = useCulinaryData();
  
  const restaurant = restaurants.find(r => r.id === id);
  const mainChef = restaurant?.appearances[0]?.chef;

  if (isLoading) return <div className="h-screen flex items-center justify-center">Loading...</div>;
  if (!restaurant) return <div className="h-screen flex items-center justify-center">Not found</div>;

  return (
    <div className="min-h-screen bg-background pb-24">
      {/* Header with Back Button */}
      <div className="sticky top-0 z-20 bg-background/80 backdrop-blur-md border-b border-border">
        <div className="max-w-2xl mx-auto px-5 py-4">
          <Link to="/explore" className="inline-flex">
            <div className="h-10 w-10 bg-secondary rounded-full flex items-center justify-center hover:bg-secondary/80 transition-colors">
              <ArrowLeft className="w-5 h-5 text-foreground" />
            </div>
          </Link>
        </div>
      </div>

      <div className="max-w-2xl mx-auto px-5 pt-6">
        <div className="bg-card rounded-2xl p-6 shadow-xl border border-border/50">
          <div className="flex justify-between items-start mb-4">
            <div>
              <h1 className="text-2xl md:text-3xl font-display font-bold text-foreground">
                {restaurant.nameKo}
              </h1>
              <div className="flex items-center gap-1.5 mt-2 text-sm text-muted-foreground">
                <MapPin className="w-4 h-4 text-primary" />
                {restaurant.address}
              </div>
            </div>
          </div>

          <div className="flex gap-2 mt-4">
            {restaurant.tags?.map((tag) => (
              <span key={tag} className="px-2.5 py-1 rounded-md bg-secondary text-xs font-medium text-secondary-foreground">
                #{tag}
              </span>
            ))}
          </div>
        </div>

        {/* Chef Section */}
        {mainChef && (
          <div className="mt-8">
            <h2 className="text-lg font-bold mb-4 font-display">The Chef</h2>
            <Link to={`/chef/${mainChef.id}`}>
              <div className="flex items-center gap-4 bg-secondary/30 p-4 rounded-xl border border-border hover:bg-secondary/50 transition-colors cursor-pointer">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-bold text-lg">{mainChef.nameKo}</h3>
                    <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded border ${
                      mainChef.team === "BLACK" 
                        ? "bg-black text-white border-black" 
                        : "bg-white text-black border-gray-300"
                    }`}>
                      {mainChef.team}
                    </span>
                  </div>
                  <p className="text-sm text-muted-foreground mt-1 line-clamp-1">
                    {mainChef.tags?.join(" • ")}
                  </p>
                </div>
              </div>
            </Link>
          </div>
        )}

        {/* Links / Actions */}
        <div className="mt-8">
          {restaurant.links?.naver && (
            <a href={restaurant.links.naver} target="_blank" rel="noopener noreferrer">
              <Button className="w-full h-12 text-base font-semibold bg-[#03C75A] hover:bg-[#03C75A]/90" size="lg">
                <MapPin className="w-4 h-4 mr-2" />
                네이버 지도로 보기
              </Button>
            </a>
          )}
        </div>

        {/* Appearances */}
        {restaurant.appearances.filter(app => app.season !== null && app.round).length > 0 && (
          <div className="mt-8">
            <h2 className="text-lg font-bold mb-4 font-display">Competition History</h2>
            <div className="space-y-3">
              {restaurant.appearances
                .filter(app => app.season !== null && app.round)
                .map((app, i) => (
                <div key={i} className="flex items-center justify-between p-4 rounded-xl bg-card border border-border">
                  <div className="flex items-center gap-3">
                    <div className="h-10 w-10 rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold">
                      S{app.season}
                    </div>
                    <div>
                      <p className="font-medium text-sm">{app.round}</p>
                      {app.rank && <p className="text-xs text-muted-foreground">Ranked #{app.rank}</p>}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
