#!/usr/bin/env escript
%% SPDX-License-Identifier: MIT
%% Local JSON-RPC over standard input and output. Requires Erlang/OTP 27+.
-mode(compile).
-define(URI, <<"ui://knotmemo/review-v1.html">>).
-define(MIME, <<"text/html;profile=mcp-app">>).
main(Args) ->
    Path=filename:join(filename:dirname(escript:script_name()),"index.html"),
    {ok, Html}=file:read_file(Path),
    case Args of
        ["--test"] -> test(Html);
        [] -> io:setopts(standard_io,[binary,{encoding,latin1}]), loop(Html);
        _ -> halt(2)
    end.

loop(Html) ->
    case io:get_line(standard_io, "") of
        eof -> ok;
        {error,_} -> halt(1);
        Line ->
            Reply = case byte_size(Line) > 65536 of
                true -> failure(null,-32600,<<"Request too large">>);
                false ->
                    try handle(json:decode(Line),Html)
                    catch _:_ -> failure(null,-32700,<<"Invalid JSON">>) end
            end,
            case Reply of
                silent -> ok;
                _ -> io:put_chars(standard_io,[json:encode(Reply),10])
            end,
            loop(Html)
    end.

failure(Id,Code,Msg) -> #{jsonrpc => <<"2.0">>, id => Id, error => #{code => Code, message => Msg}}.
handle(#{<<"jsonrpc">> := <<"2.0">>, <<"method">> := Method}=Msg,Html) when is_binary(Method) ->
    case maps:find(<<"id">>,Msg) of
        error -> silent;
        {ok,Id} when is_binary(Id); is_integer(Id) ->
            case request(Method,maps:get(<<"params">>,Msg,#{}),Html) of
                {bad,Code,Why} -> failure(Id,Code,Why);
                Payload -> #{jsonrpc => <<"2.0">>,id => Id,result => Payload}
            end;
        _ -> failure(null,-32600,<<"Invalid ID">>)
    end;
handle(_,_) -> failure(null,-32600,<<"Invalid request">>).

request(<<"initialize">>,_,_) ->
    #{protocolVersion => <<"2025-11-25">>, capabilities => #{tools => #{}, resources => #{}},
      serverInfo => #{name => <<"knotmemo-sample">>, version => <<"1.0.0">>}};
request(<<"ping">>,_,_) -> #{};
request(<<"resources/list">>,_,_) ->
    #{resources => [#{uri => ?URI, name => <<"Fictional card">>, mimeType => ?MIME}]};
request(<<"resources/read">>,#{<<"uri">> := ?URI},Html) ->
    #{contents => [#{uri => ?URI,mimeType => ?MIME,text => Html,
       '_meta' => #{ui => #{csp => #{connectDomains => [],resourceDomains => []}}}}]};
request(<<"tools/list">>,_,_) ->
    #{tools => [#{name => <<"review_sample">>, title => <<"Review a fictional card">>,
      description => <<"Select work or minimal. Never submit personal data.">>,
      inputSchema => #{type => <<"object">>,additionalProperties => false,
        properties => #{preset => #{type => <<"string">>,enum => [<<"work">>,<<"minimal">>]}}},
      annotations => #{readOnlyHint => true,destructiveHint => false,openWorldHint => false,idempotentHint => true},
      '_meta' => #{ui => #{resourceUri => ?URI},'openai/outputTemplate' => ?URI}}]};
request(<<"tools/call">>,#{<<"name">> := <<"review_sample">>}=P,_) ->
    case maps:get(<<"arguments">>,P,#{}) of
        A when is_map(A), map_size(A) =:= 0 -> sample(<<"work">>);
        #{<<"preset">> := Choice}=A when map_size(A) =:= 1, (Choice =:= <<"work">> orelse Choice =:= <<"minimal">>) ->
            sample(Choice);
        _ -> {bad,-32602,<<"Only work or minimal is supported">>}
    end;
request(M,_,_) when M =:= <<"resources/read">>; M =:= <<"tools/call">> ->
    {bad,-32602,<<"Unknown resource or tool">>};
request(_,_,_) -> {bad,-32601,<<"Method not found">>}.

sample(Choice) ->
    Text=case Choice of
        <<"minimal">> -> <<"Fictional card. Mira Sample. Name only.">>;
        <<"work">> -> <<"Fictional card. Mira Sample, Design lead, Example Studio, mira@example.com. Phone excluded by default.">>
    end,
    #{content => [#{type => <<"text">>,text => Text}],
      structuredContent => #{demo => <<"knotmemo-v1">>,preset => Choice},
      '_meta' => #{'openai/outputTemplate' => ?URI}}.

test(Html) ->
    #{tools := [_]}=request(<<"tools/list">>,#{},Html),
    #{contents := [#{text := Html}]}=request(<<"resources/read">>,#{<<"uri">> => ?URI},Html),
    M=#{<<"name">> => <<"review_sample">>},
    #{structuredContent := #{preset := <<"work">>}}=request(<<"tools/call">>,M,Html),
    #{structuredContent := #{preset := <<"minimal">>}}=request(<<"tools/call">>,M#{<<"arguments">> => #{<<"preset">> => <<"minimal">>}},Html),
    {bad,-32602,_}=request(<<"tools/call">>,M#{<<"arguments">> => #{<<"extra">> => true}},Html),
    silent=handle(#{<<"jsonrpc">> => <<"2.0">>,<<"method">> => <<"notifications/initialized">>},Html),
    io:format("Six checks passed.~n").
