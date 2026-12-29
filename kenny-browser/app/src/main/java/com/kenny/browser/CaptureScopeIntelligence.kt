package com.kenny.browser
import java.net.URI
import java.util.Locale

object CaptureScopeIntelligence {
 const val TARGETED="targeted"
 const val EXTENDED="extended"
 const val COMPLETE="complete"
 data class Decision(val allowed:Boolean,val reason:String)
 private val unsafe=Regex("(^|/)(logout|log-out|signout|sign-out|delete|remove|unsubscribe|checkout|payment|purchase|cancel|oauth|authorize)(/|$)",RegexOption.IGNORE_CASE)
 private val global=setOf("about","contact","help","support","careers","jobs","press","pricing","partners","advertising","privacy","terms","login","logout","signup","register","search")
 private val github=setOf("tree","blob","blame","commits","commit","branches","tags","releases","issues","pull","actions","wiki","projects","discussions","compare","graphs","network","stargazers","watchers","forks")
 fun decide(startUrl:String,candidateUrl:String,mode:String):Decision {
  val start=runCatching{URI(startUrl)}.getOrNull()?:return Decision(false,"URL de départ invalide")
  val candidate=runCatching{URI(candidateUrl)}.getOrNull()?:return Decision(false,"URL candidate invalide")
  val host=cleanHost(start.host)
  if(host.isBlank()||cleanHost(candidate.host)!=host)return Decision(false,"Hôte différent")
  if(!candidate.scheme.equals("https",true)&&!candidate.scheme.equals("http",true))return Decision(false,"Schéma non web")
  val path=cleanPath(candidate.path)
  if(unsafe.containsMatchIn(path))return Decision(false,"Action sensible")
  val startPath=cleanPath(start.path)
  val s=startPath.split('/').filter{it.isNotBlank()}
  val c=path.split('/').filter{it.isNotBlank()}
  if(host=="github.com"&&s.size>=2){
   if(c.size<2||c.take(2)!=s.take(2))return Decision(false,"Hors du dépôt GitHub")
   if(c.size==2)return Decision(true,"Dépôt ciblé")
   val section=c[2].lowercase(Locale.ROOT)
   return Decision(section in github,if(section in github)"Section du dépôt" else "Navigation globale")
  }
  if(host=="youtube.com"||host=="m.youtube.com"){
   if(startPath=="/watch"){
    val same=path=="/watch"&&query(start,"v")==query(candidate,"v")
    return Decision(same,"Vidéo ciblée")
   }
   val channel=when{
    s.firstOrNull()?.startsWith("@")==true->s.take(1)
    s.size>=2&&s[0] in setOf("channel","c","user")->s.take(2)
    else->emptyList()
   }
   if(channel.isNotEmpty()){
    val ok=c.size>=channel.size&&c.take(channel.size)==channel
    return Decision(ok,if(ok)"Contenu de la chaîne" else "Autre rubrique YouTube")
   }
  }
  if(host.endsWith("wikipedia.org")&&s.firstOrNull()=="wiki"){
   val article=c.getOrNull(1).orEmpty()
   val ns=article.substringBefore(':').lowercase(Locale.ROOT)
   val excluded=setOf("special","talk","user","user_talk","wikipedia","file","mediawiki","template","help","category","portal","draft")
   val ok=c.firstOrNull()=="wiki"&&article.isNotBlank()&&ns !in excluded
   return Decision(ok,if(ok)"Lien d’article Wikipédia" else "Espace de maintenance Wikipédia")
  }
  if(mode==COMPLETE)return Decision(true,"Même hôte, exploration complète")
  if(mode==EXTENDED){
   val ok=s.isEmpty()||c.firstOrNull()==s.firstOrNull()
   return Decision(ok,if(ok)"Même section principale" else "Autre section")
  }
  if(s.isEmpty()){
   val ok=c.firstOrNull()?.lowercase(Locale.ROOT) !in global
   return Decision(ok,if(ok)"Contenu du site" else "Navigation globale")
  }
  val ok=c.size>=s.size&&c.take(s.size)==s
  return Decision(ok,if(ok)"Sous-page ciblée" else "Hors du chemin ciblé")
 }
 private fun cleanHost(v:String?)=v.orEmpty().lowercase(Locale.ROOT).removePrefix("www.")
 private fun cleanPath(v:String?)=v.orEmpty().ifBlank{"/"}.let{if(it.length>1)it.trimEnd('/') else it}
 private fun query(uri:URI,key:String):String?=uri.rawQuery.orEmpty().split('&').mapNotNull{
  val p=it.split('=',limit=2);if(p.firstOrNull()==key)p.getOrNull(1) else null
 }.firstOrNull()
}